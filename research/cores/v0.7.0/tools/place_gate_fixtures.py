"""Place the two new gate fixtures under ``tests/data/metal`` (release-0.7.0 slice 33, R24).

``[--out DIR]`` (default ``tests/data/metal``). For ``pt_oa_arh`` and ``ru_ins_ch3`` it runs the
audited builder into a temporary directory, requires the four ``.xyz`` files to be
byte-identical to the measure fixture and to that ``fixture.json``'s ``outputs`` sha256s, then
copies them as bytes into ``<out>/<rxn>/H/`` with ``fixture.json`` = the builder's record, its
``command`` replaced by this tool's, plus ``placed_from``, ``expected_run_diff`` and
``expected_basis``. A mismatch exits 1 and writes nothing. No calculator; no coordinate is typed.
"""

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

REPO: Final = Path(__file__).resolve().parents[4]
TOOLS: Final = Path(__file__).resolve().parent
DEFAULT_OUT: Final = "tests/data/metal"
COMMAND: Final = "uv run python research/cores/v0.7.0/tools/place_gate_fixtures.py"
XYZ: Final = ("r_key.xyz", "p_key.xyz", "r_run.xyz", "p_run.xyz")
REFERENCE_ROOT: Path = REPO
"""Where the measure fixtures are read from (repo-relative paths below; a test may move it)."""

# rxn -> (builder, the fixture directory under the builder's --out, the measure fixture,
# the declared relaxed run diff (slice 33 item 2), its basis).
ITEMS: Final[dict[str, tuple[str, str, str, dict[str, list[list[int]]], str]]] = {
    "pt_oa_arh": (
        "build_pt_arh.py",
        ".",
        "research/cores/v0.7.0/measure-r19/pt-arh/fixture",
        {"forming": [[6, 12]], "breaking": [[0, 6], [1, 12]]},
        "R19 relax check PASS (slice 29); TJ A: Pt(dhpe)+benzene (Rec), "
        "advisor row qitem-20261209223858-7c25fc87",
    ),
    "ru_ins_ch3": (
        "build_ru_alkyl.py",
        "ru-ch3/fixture",
        "research/cores/v0.7.0/measure-r21/ru-ch3/fixture",
        {"forming": [[0, 7], [3, 6]], "breaking": [[6, 7]]},
        "E, a ruling not a pass: TJ 'I agree with your recommendation of E + UMA', "
        "relay row qitem-20261210225339-d693f363 (R22); slices 31 and 32 PASS",
    ),
}


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def prepare(rxn: str, scratch: Path) -> dict[str, bytes] | str:
    """Return the placed files of ``rxn`` by name, or the reason they cannot be placed."""
    builder, sub, measure, expected, basis = ITEMS[rxn]
    out = scratch / rxn
    completed = subprocess.run(
        [sys.executable, "-B", str(TOOLS / builder), "--out", str(out)],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        return f"{builder} exited {completed.returncode}"
    built, reference = out / sub, REFERENCE_ROOT / measure
    recorded = json.loads((reference / "fixture.json").read_text(encoding="utf-8"))["outputs"]
    files: dict[str, bytes] = {}
    for name in XYZ:
        data = (built / name).read_bytes()
        if data != (reference / name).read_bytes() or _sha(data) != recorded.get(name):
            return f"{name} differs from {measure}"
        files[name] = data
    record: dict[str, Any] = json.loads((built / "fixture.json").read_text(encoding="utf-8"))
    if record.get("rxn") != rxn:
        return f"{builder} wrote rxn={record.get('rxn')}"
    record["command"] = COMMAND
    record["placed_from"] = measure
    record["expected_run_diff"] = {
        action: sorted(sorted(pair) for pair in pairs) for action, pairs in expected.items()
    }
    record["expected_basis"] = basis
    files["fixture.json"] = (json.dumps(record, indent=1, sort_keys=True) + "\n").encode()
    return files


def main(argv: Sequence[str] | None = None) -> int:
    """Check both items, then write them; exit 1 and write nothing on any mismatch."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0], allow_abbrev=False)
    parser.add_argument("--out", type=Path, default=REPO / DEFAULT_OUT)
    args = parser.parse_args(argv)
    placed: dict[str, dict[str, bytes]] = {}
    with tempfile.TemporaryDirectory() as scratch:
        for rxn in ITEMS:
            result = prepare(rxn, Path(scratch))
            if isinstance(result, str):
                print(f"PLACE {rxn} REFUSED: {result}", file=sys.stderr)
                return 1
            placed[rxn] = result
    for rxn, files in placed.items():
        directory = args.out / rxn / "H"
        directory.mkdir(parents=True, exist_ok=True)
        for name, data in files.items():
            (directory / name).write_bytes(data)
        print(f"PLACED {rxn} from {ITEMS[rxn][2]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
