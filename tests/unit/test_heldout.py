"""The local-only Ru held-out, its key end points and ``check_heldout.py`` (slices 08 and 20)."""

import hashlib
import importlib.util
import shutil
import subprocess
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.library import covalent_graph, diff_reactant_product

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO = Path(__file__).resolve().parents[2]
TOOLS = REPO / "research/cores/v0.7.0/tools"
RU_DIR = REPO / "tests/data/heldout/ru"
# sha256 of the six local-only files (the TSs are eta a47e3fd's).
SHA256 = {
    "ru/TS_trans.xyz": "f325eca08e8434d6805347dfeed09a6e879934513b953dc14d2863070f095469",
    "ru/TS_cis.xyz": "b4cea60998ba1b84615f33f4c2f7ca172cf3445ce6674c6b39fe5b1ac1dd4f54",
    "ru/TS_trans/r_key.xyz": "d45408a383f4cb04a3711fef373e33c563fadeb7f3f030e8003cd9ecccad443a",
    "ru/TS_trans/p_key.xyz": "860e21eb43c9f2014058b6e9c48d4152ff083efd6420eea93daa3042ee347f18",
    "ru/TS_cis/r_key.xyz": "6bc08391f93182b4af2e57c0be19eb623b19fb54002fa5a5c1c7b6aa71ac3f8f",
    "ru/TS_cis/p_key.xyz": "54677f1b26cd0e04e476e3a6bf88f9f7c63f38b83480dbcc0f218e81bcb920b0",
}
# (F, K) per case: eta case.yaml forming_bonds.
PAIR = {"TS_trans": (94, 95), "TS_cis": (95, 94)}
RU_KEYS = sorted(
    (
        "C_sp2_cn3--forming:ring4--Ru_sd_cn3@Ru",
        "C_sp2_cn3--forming:ring4--C_sp2_cn3@Ru",
        "C_sp2_cn3--C_sp2_cn3--Ru_sd_cn3--C_sp2_cn3@Ru",
        "C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--Ru_sd_cn3@Ru",
    )
)


def _tool(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, TOOLS / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # No bytecode: check_cores scans research/cores, and a .pyc holds the checkout's path.
    path = TOOLS / f"{name}.py"
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


HELPER = _tool("ru_heldout")
# Resolved once, at import: guard_home points HOME at tmp_path inside every test, so the default
# root (under Path.home()) would be wrong there. Present-path calls pass RU_ROOT explicitly.
RU_ROOT: Path = HELPER.heldout_root()


def require_ru(root: Path) -> Path:
    """Return ``root`` when all six files are ``ok``; fail on a mismatch, else skip."""
    states = HELPER.status(root)
    wrong = [rel for rel, state in states.items() if state == "FAIL:sha256"]
    if wrong:
        pytest.fail(f"sha256 differs from SOURCES.md under {root}: {', '.join(wrong)}")
    if any(state != "ok" for state in states.values()):
        pytest.skip(
            f"Ru held-out TSs absent under {root}/ru "
            "(local-only; see tests/data/heldout/ru/SOURCES.md)"
        )
    return root


def _mismatched(root: Path) -> Path:
    for rel in SHA256:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text("other bytes\n")
    return root


def read_xyz(path: Path) -> tuple[list[str], np.ndarray]:
    """Read the symbols and positions of an XYZ file."""
    lines = path.read_text().splitlines()
    rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


def test_ru_heldout_sources() -> None:
    """``SOURCES.md`` records where the files came from, where they live and their sha256."""
    text = (RU_DIR / "SOURCES.md").read_text()
    assert HELPER.expected() == SHA256
    for needle in (
        "10.1021/acs.jpca.1c09336",
        "CC BY 4.0",
        "no licence of its own",
        "qitem-20261207230515-d3794274",
        "held-out use only",
        "B3LYP-D3/LACVP**",
        "S17",
        "S21",
        "a47e3fd",
        "tests/e2e/data/cases/ru-metathesis-martinez2022/xyz/",
        "ETA_TSOPT_HELDOUT_DIR",
        "local-only",
        "qitem-20261208143028-6beb33c61aff053e",
    ):
        assert needle in text, needle
    assert "/home/" not in text


def test_ru_heldout_bytes() -> None:
    """The local TSs are eta's bytes."""
    root = require_ru(RU_ROOT)
    for rel in ("ru/TS_trans.xyz", "ru/TS_cis.xyz"):
        assert hashlib.sha256((root / rel).read_bytes()).hexdigest() == SHA256[rel]


@pytest.mark.parametrize("case", sorted(PAIR))
def test_ru_heldout_is_cn3(case: str) -> None:
    """Ru is three-coordinate in ``r_key`` and in the key diff's descriptors."""
    local = require_ru(RU_ROOT) / "ru"
    symbols, r = read_xyz(local / case / "r_key.xyz")
    _, p = read_xyz(local / case / "p_key.xyz")
    result = diff_reactant_product(symbols, r, p)
    assert result.cn[0] == 3
    assert any("Ru_sd_cn3" in b.key for b in result.bonds)


@pytest.mark.parametrize("case", sorted(PAIR))
def test_ru_heldout_graphs(case: str) -> None:
    """Both key end points have exactly the stated graphs, and the keys are ru_22_form's."""
    local = require_ru(RU_ROOT) / "ru"
    tool = _tool("build_ru_heldout")
    f, k = PAIR[case]
    assert tool.pairing((RU_DIR / "SOURCES.md").read_text(), case) == (f, k)
    symbols, ts = read_xyz(local / f"{case}.xyz")

    def d(i: int, j: int) -> float:
        return float(np.linalg.norm(ts[i] - ts[j]))

    assert d(1, f) < d(1, k) and d(0, k) < d(0, f)
    graph = covalent_graph(symbols, ts)
    hydrogens = {94: (96, 97), 95: (98, 99)}
    _, r = read_xyz(local / case / "r_key.xyz")
    _, p = read_xyz(local / case / "p_key.xyz")

    def edge(i: int, j: int) -> tuple[int, int]:
        return min(i, j), max(i, j)

    want_p = (graph | {edge(1, f), edge(0, k)}) - {edge(0, f)}
    assert covalent_graph(symbols, p) == want_p
    want_r = {e for e in graph if not {94, 95}.intersection(e)}
    want_r |= {(94, 95)} | {(c, h) for c, hs in hydrogens.items() for h in hs}
    assert covalent_graph(symbols, r) == want_r
    assert sorted(j for i, j in want_r if i == 0) == [1, 24, 73]
    result = diff_reactant_product(symbols, r, p)
    assert set(result.forming) == {edge(0, k), edge(1, f)} and result.breaking == ()
    assert sorted(x.key for x in result.bonds + result.angles + result.dihedrals) == RU_KEYS
    built = tool.build(case, RU_ROOT)
    np.testing.assert_allclose(built["r_key"], r, atol=1e-8)
    np.testing.assert_allclose(built["p_key"], p, atol=1e-8)


def test_check_heldout_all_ok(capsys: pytest.CaptureFixture[str]) -> None:
    """Six ``ok`` lines and exit 0."""
    root = require_ru(RU_ROOT)
    tool = _tool("check_heldout")
    assert tool.main(["--ru-root", str(root)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [line.split()[1:3] for line in lines] == [
        ["Pd", "2-chloropyridine"],
        ["Ni", "2-chloropyridine"],
        ["PtIr", "H-SiCl3"],
        ["Rh", "VCP+2-butyne"],
        ["Ru", "TS_trans"],
        ["Ru", "TS_cis"],
    ]
    assert all(line.endswith("descriptors=equal neighbourhood=differs ok") for line in lines)


def test_check_heldout_planted_and_rerun(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A held-out equal to a panel member fails with exit 1; ``rerun`` with no run fails."""
    tool = _tool("check_heldout")
    planted = tmp_path / "heldout"
    shutil.copytree(REPO / "tests/data/heldout", planted)
    shutil.rmtree(planted / "pd")
    shutil.copytree(REPO / "tests/data/metal/pd_oa_arcl/Me", planted / "pd")
    empty = tmp_path / "empty"
    assert tool.main(["--heldout", str(planted), "--ru-root", str(empty)]) == 1
    first = capsys.readouterr().out.splitlines()[0]
    assert first.endswith("neighbourhood=SAME FAIL")

    # The committed Pd held-out run exists now (OPR.0.7.0.46); point the rerun at a root with none,
    # so it neither finds that run nor starts a calculator.
    monkeypatch.setattr(tool, "COMMITTED", tmp_path / "no_committed")
    assert tool.main(["rerun", "--work", str(tmp_path)]) == 1
    assert capsys.readouterr().out.splitlines() == [
        f"HELDOUT rerun {family} FAIL:no_run" for family in ("pd", "ni", "ptir", "rh")
    ]


def test_ru_root_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The environment variable names the root; unset or empty gives the default."""
    monkeypatch.setenv("ETA_TSOPT_HELDOUT_DIR", str(tmp_path))
    assert HELPER.heldout_root() == tmp_path
    monkeypatch.delenv("ETA_TSOPT_HELDOUT_DIR")
    assert HELPER.heldout_root() == Path.home() / ".hacf/ts-hacf/heldout"
    monkeypatch.setenv("ETA_TSOPT_HELDOUT_DIR", "")
    assert HELPER.heldout_root() == Path.home() / ".hacf/ts-hacf/heldout"


def test_ru_absent_is_named(tmp_path: Path) -> None:
    """An empty root gives ``ABSENT`` for all six."""
    assert HELPER.status(tmp_path) == dict.fromkeys(SHA256, "ABSENT")
    for rel in SHA256:
        with pytest.raises(HELPER.RuHeldoutAbsent, match="SOURCES.md"):
            HELPER.path(rel, tmp_path)


def test_ru_sha_mismatch_fails(tmp_path: Path) -> None:
    """Other bytes are ``FAIL:sha256``, and the tests fail on them rather than skip."""
    root = _mismatched(tmp_path)
    assert HELPER.status(root) == dict.fromkeys(SHA256, "FAIL:sha256")
    for rel in SHA256:
        with pytest.raises(HELPER.RuHeldoutMismatch, match="SOURCES.md"):
            HELPER.path(rel, root)
    # A skip is not a subclass of fail, so it would escape this block and show as SKIPPED.
    try:
        require_ru(root)
    except pytest.skip.Exception:
        pytest.fail("a sha256 mismatch skipped")
    except pytest.fail.Exception:
        pass
    else:
        pytest.fail("a sha256 mismatch passed")


def test_ru_absent_skips(tmp_path: Path) -> None:
    """An absent root skips, naming ``SOURCES.md``."""
    with pytest.raises(pytest.skip.Exception, match="tests/data/heldout/ru/SOURCES.md"):
        require_ru(tmp_path)


def test_check_heldout_ru_absent(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Absent Ru files fail the check."""
    assert _tool("check_heldout").main(["--ru-root", str(tmp_path)]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert [line.split()[1] for line in lines[:4]] == ["Pd", "Ni", "PtIr", "Rh"]
    assert all(line.endswith(" ok") for line in lines[:4])
    assert lines[4:] == ["HELDOUT Ru TS_trans FAIL:absent", "HELDOUT Ru TS_cis FAIL:absent"]


def test_check_heldout_ru_mismatch(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Mismatched Ru files fail the check."""
    assert _tool("check_heldout").main(["--ru-root", str(_mismatched(tmp_path))]) == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[4:] == ["HELDOUT Ru TS_trans FAIL:sha256", "HELDOUT Ru TS_cis FAIL:sha256"]


def test_ru_heldout_not_tracked() -> None:
    """Only ``SOURCES.md`` is tracked under the Ru directory."""
    command = ["git", "ls-files", "--", "tests/data/heldout/ru"]
    found = subprocess.run(command, cwd=REPO, check=True, capture_output=True, text=True)
    assert found.stdout.splitlines() == ["tests/data/heldout/ru/SOURCES.md"]
