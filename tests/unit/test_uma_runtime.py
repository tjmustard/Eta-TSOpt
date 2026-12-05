"""US-006 and US-007: the UMA runtime, against fake fairchem, torch and omegaconf modules."""

import importlib.util
import json
import subprocess
import sys
from types import ModuleType, SimpleNamespace

import numpy as np
import pytest

from eta_tsopt.calculators import CalculatorProtocol
from eta_tsopt.calculators.uma_runtime import UMARuntimeCalculator
from eta_tsopt.errors import CalculatorRunError, CalculatorUnavailableError
from eta_tsopt.types import Molecule
from eta_tsopt.units import BOHR_ANGSTROM, HARTREE_EV

K_EV = 2.5  # eV / Angstrom^2
LAZY = ("torch", "omegaconf", "fairchem", "huggingface_hub")


class FakeTensor:
    """The few tensor methods the bridge uses, over numpy."""

    def __init__(self, data, dtype=None):
        """Wrap ``data``."""
        self.array = np.asarray(data)
        self.dtype = dtype

    def to(self, dtype):
        """Record the dtype; keep full precision so finite differences stay exact."""
        return FakeTensor(self.array, dtype)

    def view(self, *shape):
        """Reshape, keeping the dtype."""
        return FakeTensor(self.array.reshape(shape), self.dtype)

    def reshape(self, *shape):
        """Same as ``view``."""
        return self.view(*shape)

    def detach(self):
        """No graph to detach."""
        return self

    def cpu(self):
        """Already on the CPU."""
        return self

    def item(self):
        """The single value."""
        return self.array.item()

    def tolist(self):
        """As nested lists."""
        return self.array.tolist()

    def __getitem__(self, index):
        """Index."""
        return FakeTensor(self.array[index], self.dtype)


class World:
    """Records what the bridge did with the fake modules, and holds the fault switches."""

    def __init__(self):
        """Start with a conserving checkpoint, everything cached and no CUDA."""
        self.cuda = False
        self.direct_forces = False
        self.uncached: set[str] = set()
        self.fail_on = 0
        self.downloads: list[dict] = []
        self.loads: list[dict] = []
        self.data: list[SimpleNamespace] = []
        self.touched: list[str] = []


def _module(monkeypatch, name, **attributes):
    module = ModuleType(name)
    module.__dict__.update(attributes)
    monkeypatch.setitem(sys.modules, name, module)
    return module


def _install_torch(monkeypatch, world):
    _module(
        monkeypatch,
        "torch",
        float32="float32",
        float64="float64",
        long="long",
        bool="bool",
        tensor=lambda data, dtype: FakeTensor(data, dtype),
        eye=lambda n, dtype: FakeTensor(np.eye(n), dtype),
        zeros=lambda shape, dtype: FakeTensor(np.zeros(shape), dtype),
        empty=lambda shape, dtype: FakeTensor(np.empty(shape), dtype),
        cuda=SimpleNamespace(is_available=lambda: world.cuda),
    )


def _install_hub(monkeypatch, world, folder):
    class LocalEntryNotFoundError(Exception):
        pass

    class EntryNotFoundError(Exception):
        pass

    def hf_hub_download(**kwargs):
        world.downloads.append(kwargs)
        if kwargs["filename"] in world.uncached:
            raise LocalEntryNotFoundError(kwargs["filename"])
        path = folder / kwargs["filename"]
        path.write_text("fake", encoding="utf-8")
        return str(path)

    errors = _module(
        monkeypatch,
        "huggingface_hub.errors",
        LocalEntryNotFoundError=LocalEntryNotFoundError,
        EntryNotFoundError=EntryNotFoundError,
    )
    _module(monkeypatch, "huggingface_hub", hf_hub_download=hf_hub_download, errors=errors)


def _install_core(monkeypatch, world, folder):
    """``fairchem.core`` as a real package on disk, so its registry resource can be read."""
    package = folder / "fairchem_core"
    (package / "calculate").mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    entry = {
        "repo_id": "fake/UMA",
        "subfolder": "checkpoints",
        "filename": "uma-s-1p2p1.pt",
        "revision": "abc",
        "atom_refs": {"subfolder": "references", "filename": "atom_refs.yaml"},
        "form_elem_refs": {"subfolder": "references", "filename": "form_refs.yaml"},
    }
    (package / "calculate" / "pretrained_models.json").write_text(
        json.dumps({"uma-s-1p2p1": entry}), encoding="utf-8"
    )
    spec = importlib.util.spec_from_file_location(
        "fairchem.core", package / "__init__.py", submodule_search_locations=[str(package)]
    )
    core = importlib.util.module_from_spec(spec)

    def missing(name):
        world.touched.append(name)
        raise AttributeError(name)

    core.__getattr__ = missing
    monkeypatch.setitem(sys.modules, "fairchem.core", core)


def _install_fairchem(monkeypatch, world, folder):
    class AtomicData(SimpleNamespace):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            world.data.append(self)

    def predict(data):
        if world.fail_on == len(world.data):
            raise RuntimeError("out of memory")
        positions = data.pos.array
        return {
            "energy": FakeTensor([0.5 * K_EV * np.sum(positions**2)]),
            "forces": FakeTensor(-K_EV * positions),
        }

    def load_predict_unit(path, inference_settings, overrides, device, atom_refs, form_refs):
        world.loads.append(
            {
                "path": path,
                "inference_settings": inference_settings,
                "device": device,
                "atom_refs": atom_refs,
                "form_elem_refs": form_refs,
            }
        )
        regress = SimpleNamespace(direct_forces=world.direct_forces)
        backbone = SimpleNamespace(regress_config=regress)
        return SimpleNamespace(
            model=SimpleNamespace(module=SimpleNamespace(backbone=backbone)),
            inference_settings=SimpleNamespace(base_precision_dtype="float32"),
            dataset_to_tasks={"omol": []},
            predict=predict,
        )

    _module(monkeypatch, "fairchem", __path__=[])
    _install_core(monkeypatch, world, folder)
    _module(monkeypatch, "fairchem.core._config", CACHE_DIR=str(folder / "cache"))
    _module(monkeypatch, "fairchem.core.datasets")
    _module(monkeypatch, "fairchem.core.datasets.atomic_data", AtomicData=AtomicData)
    _module(monkeypatch, "fairchem.core.units")
    _module(monkeypatch, "fairchem.core.units.mlip_unit", load_predict_unit=load_predict_unit)


@pytest.fixture
def world(monkeypatch, tmp_path):
    """Inject the fake modules."""
    record = World()
    _install_torch(monkeypatch, record)
    omega = SimpleNamespace(load=lambda path: {"refs": f"refs of {path.name}", "name": path.name})
    _module(monkeypatch, "omegaconf", OmegaConf=omega)
    _install_hub(monkeypatch, record, tmp_path)
    _install_fairchem(monkeypatch, record, tmp_path)
    return record


def radical_cation() -> Molecule:
    """H2O+, a doublet."""
    return Molecule(
        symbols=["O", "H", "H"],
        coordinates=[[0.0, 0.0, 0.1173], [0.0, 0.7572, -0.4692], [0.0, -0.7572, -0.4692]],
        charge=1,
        spin_multiplicity=2,
    )


def test_bad_task():
    """Only the omol task."""
    with pytest.raises(ValueError, match="task_name"):
        UMARuntimeCalculator(task_name="oc20")


def test_bad_device():
    """Only auto, cpu and cuda."""
    with pytest.raises(ValueError, match="device"):
        UMARuntimeCalculator(device="mps")


@pytest.mark.parametrize(
    "name", ["torch", "omegaconf", "fairchem.core._config", "fairchem.core.units.mlip_unit"]
)
def test_missing_module(world, monkeypatch, name):
    """A missing package is unavailable, with the install hint."""
    monkeypatch.setitem(sys.modules, name, None)
    with pytest.raises(CalculatorUnavailableError, match="install fairchem-core"):
        UMARuntimeCalculator()


@pytest.mark.parametrize("filename", ["uma-s-1p2p1.pt", "atom_refs.yaml", "form_refs.yaml"])
def test_uncached_file(world, filename):
    """An uncached checkpoint or reference file is unavailable."""
    world.uncached.add(filename)
    with pytest.raises(CalculatorUnavailableError, match="install fairchem-core"):
        UMARuntimeCalculator()


def test_missing_checkpoint_path(world, tmp_path):
    """A checkpoint path that is not a file is unavailable."""
    with pytest.raises(CalculatorUnavailableError, match="install fairchem-core"):
        UMARuntimeCalculator(checkpoint=tmp_path / "absent.pt")


def test_unknown_model(world):
    """A name the registry does not hold is unavailable."""
    with pytest.raises(CalculatorUnavailableError, match="no usable 'uma-x'"):
        UMARuntimeCalculator(model_name="uma-x")


def test_cuda_without_cuda(world):
    """Asking for CUDA without it is unavailable."""
    with pytest.raises(CalculatorUnavailableError, match="CUDA"):
        UMARuntimeCalculator(device="cuda")


@pytest.mark.parametrize(
    ("device", "cuda", "chosen"),
    [("auto", False, "cpu"), ("auto", True, "cuda"), ("cpu", True, "cpu"), ("cuda", True, "cuda")],
)
def test_device_choice(world, device, cuda, chosen):
    """``auto`` takes CUDA when there is one."""
    world.cuda = cuda
    assert UMARuntimeCalculator(device=device).device == chosen
    assert world.loads[0]["device"] == chosen


def test_import_needs_no_torch_or_fairchem():
    """Importing the module imports none of the optional packages, even when they are absent."""
    code = (
        "import sys\n"
        f"sys.modules.update(dict.fromkeys({LAZY!r}, None))\n"
        "import eta_tsopt.calculators.uma_runtime\n"
        f"assert all(sys.modules[name] is None for name in {LAZY!r})\n"
        "assert not [m for m in sys.modules if m.startswith(('torch.', 'fairchem.'))]\n"
    )
    subprocess.run([sys.executable, "-c", code], check=True)


def test_a_builds_atomic_data_directly(world):
    """(a) AtomicData with eta's fields; no fairchem.core attribute is touched."""
    UMARuntimeCalculator().evaluate(radical_cation())
    (data,) = world.data
    np.testing.assert_array_equal(data.cell.array, np.eye(3)[None])
    assert not data.pbc.array.any() and data.pbc.array.shape == (1, 3)
    assert data.edge_index.array.shape == (2, 0)
    assert data.cell_offsets.array.shape == (0, 3)
    assert data.nedges.tolist() == [0]
    assert data.natoms.tolist() == [3]
    assert data.atomic_numbers.tolist() == [8, 1, 1]
    assert data.tags.tolist() == [0, 0, 0] and data.fixed.tolist() == [0, 0, 0]
    assert data.dataset == "omol" and data.sid == [""]
    assert data.pos.dtype == "float32"
    assert world.touched == []


def test_b_sets_charge_and_spin(world):
    """(b) Charge and spin multiplicity are always set."""
    UMARuntimeCalculator().evaluate(radical_cation())
    assert world.data[0].charge.tolist() == [1]
    assert world.data[0].spin.tolist() == [2]


def test_c_loads_high_precision(world):
    """(c) High-precision inference settings, with the references."""
    UMARuntimeCalculator()
    (load,) = world.loads
    assert load["inference_settings"] == "high-precision"
    assert load["path"].endswith("uma-s-1p2p1.pt")
    assert load["atom_refs"]["name"] == "atom_refs.yaml"
    assert load["form_elem_refs"] == "refs of form_refs.yaml"


@pytest.mark.parametrize("explicit", [False, True])
def test_d_never_downloads(world, tmp_path, explicit):
    """(d) Every Hugging Face lookup is local only."""
    checkpoint = tmp_path / "own.pt" if explicit else None
    if checkpoint is not None:
        checkpoint.write_text("fake", encoding="utf-8")
    UMARuntimeCalculator(checkpoint=checkpoint)
    assert len(world.downloads) == (2 if explicit else 3)
    assert all(call["local_files_only"] is True for call in world.downloads)
    if explicit:
        assert world.loads[0]["path"] == str(checkpoint)


def test_e_refuses_direct_forces(world):
    """(e) A direct-force checkpoint is refused at construction."""
    world.direct_forces = True
    with pytest.raises(CalculatorRunError, match="direct-force"):
        UMARuntimeCalculator()


def test_f_converts_units(world):
    """(f) eV to Hartree and eV/Angstrom to Hartree/Bohr."""
    calculator = UMARuntimeCalculator()
    state = radical_cation()
    before = state.model_dump()
    result = calculator.evaluate(state)
    x = state.coords_array()
    assert isinstance(calculator, CalculatorProtocol)
    assert result.energy_hartree == pytest.approx(0.5 * K_EV * np.sum(x**2) / HARTREE_EV)
    np.testing.assert_allclose(
        result.forces_hartree_per_bohr, -K_EV * x * BOHR_ANGSTROM / HARTREE_EV
    )
    assert result.hessian_hartree_per_bohr2 is None
    assert calculator.evaluate(state, forces=False).forces_hartree_per_bohr is None
    assert state.model_dump() == before


def test_g_finite_difference_hessian(world):
    """(g) A 0.005 Bohr finite-difference Hessian from 6N more predictions."""
    result = UMARuntimeCalculator().evaluate(radical_cation(), forces=False, hessian=True)
    assert len(world.data) == 1 + 6 * 3
    assert result.fd_gradient_runs == 6 * 3
    assert result.hessian_method == "finite_difference"
    hessian = result.hessian_hartree_per_bohr2
    np.testing.assert_allclose(hessian, K_EV * BOHR_ANGSTROM**2 / HARTREE_EV * np.eye(9), atol=1e-8)
    assert np.array_equal(hessian, hessian.T)
    step = world.data[1].pos.array[0, 0] - world.data[0].pos.array[0, 0]
    assert step == pytest.approx(0.005 * BOHR_ANGSTROM)


def test_failed_prediction_aborts_the_hessian(world):
    """A failure on a displaced point returns nothing."""
    calculator = UMARuntimeCalculator()
    world.fail_on = 4
    with pytest.raises(CalculatorRunError, match="prediction failed"):
        calculator.evaluate(radical_cation(), hessian=True)
    assert len(world.data) == 4
