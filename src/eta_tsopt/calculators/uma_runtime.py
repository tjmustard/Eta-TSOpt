"""UMA (``omol`` task) through a user-installed fairchem-core, offline.

from Eta-RxnCat src/eta_rxncat/engines/_fairchem_bridge.py + src/eta_rxncat/engines/uma_direct.py @ 3b6d17b86c6bd28e4f8a0b86473d3cd801368cc6 (MIT), ported: Engine/StageConfig/keying removed; TS calculator protocol; omol only; no extra

Call path reproduced from fairchem-core 2.26:

1. The registry entry in ``fairchem/core/calculate/pretrained_models.json`` gives ``repo_id``,
   ``subfolder``, ``filename``, ``revision`` and the reference files (``atom_refs``,
   ``form_elem_refs``, read with ``OmegaConf.load``; ``form_elem_refs`` uses its ``refs`` key).
   Each file is looked up with ``hf_hub_download(..., local_files_only=True)``: nothing is ever
   downloaded.
2. ``load_predict_unit(path, inference_settings, device=..., atom_refs=..., form_elem_refs=...)``
   builds the predict unit.
3. ``inference_settings`` is ``high-precision`` (full FP32): fairchem's ``default`` is TF32 / UMA
   Nitro on CUDA and makes CPU and CUDA differ by up to 1.1e-4 eV and 6.9e-4 eV/A on water.
4. Direct-force checkpoints are refused after load
   (``unit.model.module.backbone.regress_config.direct_forces``).
5. The input is ``fairchem.core.datasets.atomic_data.AtomicData`` built directly, as
   fairchem's ``AtomicData.from_ase`` would for a molecule: positions in the predict unit's
   ``base_precision_dtype``, identity cell, no PBC, no external edges, tags and fixed zeros,
   ``charge`` and ``spin`` (the multiplicity) always set, ``dataset`` the task.

``ase`` is never imported here (fairchem's own modules may load it in-process). torch,
omegaconf, huggingface_hub and fairchem are imported inside functions only. No credential is
read, printed or recorded: ``huggingface_hub`` resolves cached files by itself.

fairchem-core is not a dependency of Eta-TSOpt; install it yourself to use this module.
"""  # noqa: E501

import importlib
import json
import math
import os
from collections.abc import Mapping
from importlib import resources
from pathlib import Path
from typing import Any, Final

from eta_tsopt.calculators._fd import fd_hessian
from eta_tsopt.elements import ATOMIC_NUMBERS
from eta_tsopt.errors import CalculatorRunError, CalculatorUnavailableError
from eta_tsopt.types import EvalResult, Molecule
from eta_tsopt.units import (
    angstrom_to_bohr,
    bohr_to_angstrom,
    ev_per_angstrom_to_hartree_per_bohr,
    ev_to_hartree,
)

INSTALL_HINT: Final = (
    "install fairchem-core yourself (Eta-TSOpt declares no extra for it) and cache the gated "
    "checkpoint with a Hugging Face login, or pass checkpoint=..."
)
"""How to provision UMA (named in every ``CalculatorUnavailableError``)."""

_INFERENCE_SETTINGS: Final = "high-precision"
_FD_STEP_BOHR: Final = 0.005


def _unavailable(reason: str) -> CalculatorUnavailableError:
    return CalculatorUnavailableError(f"UMA unavailable: {reason}; {INSTALL_HINT}")


def _registry(name: str) -> Mapping[str, Any]:
    """Return fairchem's registry entry for ``name``, with fairchem's cache directory.

    Read from the package's ``calculate/pretrained_models.json`` and ``_config.CACHE_DIR``, the
    sources fairchem's ``pretrained_mlip`` builds its registry from.
    """
    config = importlib.import_module("fairchem.core._config")
    registry = resources.files("fairchem.core") / "calculate" / "pretrained_models.json"
    entry = json.loads(registry.read_text(encoding="utf-8"))[name]
    return {
        "repo_id": entry["repo_id"],
        "subfolder": entry.get("subfolder"),
        "filename": entry["filename"],
        "revision": entry.get("revision"),
        "atom_refs": entry.get("atom_refs"),
        "form_elem_refs": entry.get("form_elem_refs"),
        "cache_dir": config.CACHE_DIR,
    }


def _cached(entry: Mapping[str, Any], subfolder: str, filename: str) -> Path:
    """Return a file already in fairchem's Hugging Face cache (never downloads)."""
    hub = importlib.import_module("huggingface_hub")
    errors = importlib.import_module("huggingface_hub.errors")
    try:
        return Path(
            hub.hf_hub_download(
                repo_id=entry["repo_id"],
                filename=filename,
                subfolder=subfolder,
                revision=entry["revision"],
                cache_dir=entry["cache_dir"],
                local_files_only=True,
            )
        )
    except (errors.LocalEntryNotFoundError, errors.EntryNotFoundError, FileNotFoundError) as exc:
        raise FileNotFoundError(f"{entry['repo_id']}/{subfolder}/{filename} is not cached") from exc


def _resolve(
    model_name: str, checkpoint: str | os.PathLike[str] | None
) -> tuple[Path, Path | None, Path | None]:
    """Locate the checkpoint and the reference files without downloading anything.

    Returns:
        The checkpoint, ``atom_refs`` and ``form_elem_refs`` paths.

    Raises:
        CalculatorUnavailableError: If fairchem, the registry entry or a file is missing.
    """
    try:
        entry = _registry(model_name)
        if checkpoint is not None:
            weights = Path(checkpoint).expanduser()
            if not weights.is_file():
                raise FileNotFoundError(f"checkpoint {weights} is not a file")
        else:
            weights = _cached(entry, entry["subfolder"], entry["filename"])
        atom_refs, form_refs = (
            _cached(entry, entry[key]["subfolder"], entry[key]["filename"])
            if entry[key] is not None
            else None
            for key in ("atom_refs", "form_elem_refs")
        )
    except ImportError as exc:
        raise _unavailable(f"missing package ({exc})") from exc
    except FileNotFoundError as exc:
        raise _unavailable(str(exc)) from exc
    except KeyError as exc:
        raise _unavailable(f"fairchem's registry has no usable {model_name!r} entry") from exc
    return weights, atom_refs, form_refs


def _load_unit(
    checkpoint: Path, atom_refs: Path | None, form_refs: Path | None, device: str
) -> tuple[Any, str]:
    """Call ``load_predict_unit`` as fairchem's ``get_predict_unit`` does.

    Returns:
        The predict unit and the device it was loaded on.
    """
    try:
        torch = importlib.import_module("torch")
        omegaconf = importlib.import_module("omegaconf")
        mlip_unit = importlib.import_module("fairchem.core.units.mlip_unit")
    except ImportError as exc:
        raise _unavailable(f"missing package ({exc})") from exc
    cuda = bool(torch.cuda.is_available())
    if device == "cuda" and not cuda:
        raise _unavailable("device 'cuda' requested but CUDA is not available")
    chosen = "cuda" if device == "cuda" or (device == "auto" and cuda) else "cpu"
    try:
        atom = omegaconf.OmegaConf.load(atom_refs) if atom_refs else None
        form = omegaconf.OmegaConf.load(form_refs)["refs"] if form_refs else None
        unit = mlip_unit.load_predict_unit(
            str(checkpoint), _INFERENCE_SETTINGS, None, chosen, atom, form
        )
    except (RuntimeError, ValueError, KeyError, OSError) as exc:
        raise CalculatorRunError(f"cannot load {checkpoint.name}: {exc}") from exc
    return unit, chosen


def direct_forces(unit: Any) -> bool:
    """Whether the loaded model regresses forces directly (fairchem 2.26 config flag)."""
    backbone = unit.model.module.backbone
    config = getattr(backbone, "regress_config", None)
    return bool(getattr(config, "direct_forces", False))


def _check_unit(unit: Any, task: str) -> None:
    """Refuse a direct-force model (forces not -dE/dx) or one without the task."""
    if direct_forces(unit):
        raise CalculatorRunError("direct-force checkpoint refused: its forces are not -dE/dx")
    if task not in getattr(unit, "dataset_to_tasks", {task: None}):
        raise CalculatorRunError(f"checkpoint has no {task!r} task")


class UMARuntimeCalculator:
    """UMA single points with conserving forces and a finite-difference Hessian."""

    def __init__(
        self,
        model_name: str = "uma-s-1p2p1",
        task_name: str = "omol",
        device: str = "auto",
        checkpoint: str | os.PathLike[str] | None = None,
    ) -> None:
        """Resolve the weights offline and load the predict unit.

        Args:
            model_name: Name in fairchem's model registry.
            task_name: Only ``omol``.
            device: ``auto``, ``cpu`` or ``cuda``.
            checkpoint: Path of the weights; default: fairchem's Hugging Face cache.

        Raises:
            ValueError: If the task or device is not usable.
            CalculatorUnavailableError: If torch, fairchem or a file is missing, or CUDA was
                asked for and is not available.
            CalculatorRunError: If loading fails, or the checkpoint regresses forces directly
                or lacks the task.
        """
        if task_name != "omol":
            raise ValueError(f"task_name must be 'omol', got {task_name!r}")
        if device not in ("auto", "cpu", "cuda"):
            raise ValueError(f"device must be 'auto', 'cpu' or 'cuda', got {device!r}")
        self.model_name = model_name
        self.task_name = task_name
        weights, atom_refs, form_refs = _resolve(model_name, checkpoint)
        self.predict_unit, self.device = _load_unit(weights, atom_refs, form_refs, device)
        _check_unit(self.predict_unit, task_name)

    def batch_fields(self, state: Molecule, positions_ang: list[list[float]]) -> dict[str, Any]:
        """Return the model input as plain values: Z, positions (A), charge, spin, task."""
        return {
            "atomic_numbers": [ATOMIC_NUMBERS[s] for s in state.symbols],
            "positions": [[float(v) for v in row] for row in positions_ang],
            "charge": state.charge,
            "spin": state.spin_multiplicity,
            "dataset": self.task_name,
        }

    def _atomic_data(self, fields: dict[str, Any]) -> Any:
        """Build the ``AtomicData`` for ``fields``, as ``AtomicData.from_ase`` would."""
        torch = importlib.import_module("torch")
        atomic_data = importlib.import_module("fairchem.core.datasets.atomic_data")
        dtype = self.predict_unit.inference_settings.base_precision_dtype
        n = len(fields["atomic_numbers"])
        return atomic_data.AtomicData(
            pos=torch.tensor(fields["positions"], dtype=torch.float64).to(dtype),
            atomic_numbers=torch.tensor(fields["atomic_numbers"], dtype=torch.long),
            cell=torch.eye(3, dtype=dtype).view(1, 3, 3),
            pbc=torch.zeros((1, 3), dtype=torch.bool),
            natoms=torch.tensor([n], dtype=torch.long),
            edge_index=torch.empty((2, 0), dtype=torch.long),
            cell_offsets=torch.empty((0, 3), dtype=dtype),
            nedges=torch.tensor([0], dtype=torch.long),
            charge=torch.tensor([fields["charge"]], dtype=torch.long),
            spin=torch.tensor([fields["spin"]], dtype=torch.long),
            fixed=torch.zeros(n, dtype=torch.long),
            tags=torch.zeros(n, dtype=torch.long),
            sid=[""],
            dataset=fields["dataset"],
        )

    def _energy_forces(
        self, state: Molecule, positions_ang: list[list[float]]
    ) -> tuple[float, list[list[float]]]:
        """Return (energy in eV, forces in eV/A) from the predict unit."""
        data = self._atomic_data(self.batch_fields(state, positions_ang))
        try:
            pred = self.predict_unit.predict(data)
        except (RuntimeError, ValueError, KeyError, AssertionError) as exc:
            raise CalculatorRunError(f"UMA prediction failed: {exc!r}") from exc
        energy = float(pred["energy"].detach().cpu().reshape(-1)[0].item())
        rows = pred["forces"].detach().cpu().tolist()
        forces = [[float(v) for v in row] for row in rows]
        if len(forces) != state.n_atoms or any(len(row) != 3 for row in forces):
            raise CalculatorRunError(f"UMA forces are not {state.n_atoms} x 3")
        if not all(math.isfinite(v) for v in (energy, *(v for row in forces for v in row))):
            raise CalculatorRunError("UMA returned a non-finite value")
        return energy, forces

    def evaluate(
        self, state: Molecule, *, forces: bool = True, hessian: bool = False
    ) -> EvalResult:
        """Evaluate ``state``; see ``CalculatorProtocol.evaluate``.

        A Hessian costs 6N further predictions. If any of them fails, no result is returned.

        Raises:
            CalculatorRunError: If a prediction fails or is unusable.
        """
        energy_ev, forces_ev = self._energy_forces(state, state.coordinates)
        energy = ev_to_hartree(energy_ev)
        if not (forces or hessian):
            return EvalResult(energy_hartree=energy)

        def convert(rows: list[list[float]]) -> list[list[float]]:
            return [[ev_per_angstrom_to_hartree_per_bohr(v) for v in row] for row in rows]

        force_rows = convert(forces_ev)
        if not hessian:
            return EvalResult(energy_hartree=energy, forces_hartree_per_bohr=force_rows)

        def forces_at(coords_bohr: list[list[float]]) -> list[list[float]]:
            positions = [[bohr_to_angstrom(v) for v in row] for row in coords_bohr]
            return convert(self._energy_forces(state, positions)[1])

        coords = [[angstrom_to_bohr(v) for v in row] for row in state.coordinates]
        matrix, asym = fd_hessian(forces_at, coords, _FD_STEP_BOHR)
        return EvalResult(
            energy_hartree=energy,
            forces_hartree_per_bohr=force_rows,
            hessian_hartree_per_bohr2=matrix,
            hessian_method="finite_difference",
            hessian_max_asymmetry=asym,
            fd_gradient_runs=6 * state.n_atoms,
        )
