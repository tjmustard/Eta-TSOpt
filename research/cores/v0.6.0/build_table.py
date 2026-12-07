"""The one-off step that put the v0.6.0 cores into ``conserved_cores.json``.

Run from the repository root, with the xtb binary named in the environment (``derive`` asks it for
its version)::

    uv run --frozen python research/cores/v0.6.0/build_table.py

It merges ``tools/check_cores.py derive`` of each shipped core into the shipped table, adds the gap
of each core that did not verify, and dumps the table byte-deterministically. It types no number.
"""

import json
import subprocess
import sys
from pathlib import Path

from eta_tsopt.library.cores import CoreTable, CoreTemplate3D

TABLE = Path("src/eta_tsopt/library/data/conserved_cores.json")
CORES = Path("research/cores/v0.6.0")
SHIPPED = ("diels_alder_c6_4plus2_v1",)
GAPS = {
    "pd0_pph3x2_arcl_oa_v1": (
        "v0.6.0 GFN2 run: route exit 1, not converged (tier 1.5 probe_not_converged, "
        "tier 3 max_steps); DERIVE FAIL:not_converged"
    ),
}


def main() -> None:
    """Rebuild the table from the current one, the derived entries and the gaps."""
    table = CoreTable.load(TABLE)
    templates = {t.template_id: t for t in table.templates}
    for name in SHIPPED:
        run = CORES / name
        argv = ["derive", "--template", str(run / "template.json"), "--run", str(run)]
        derived = subprocess.run(
            [sys.executable, "-I", "tools/check_cores.py", *argv],
            capture_output=True,
            text=True,
            check=True,
        )
        templates[name] = CoreTemplate3D.model_validate(json.loads(derived.stdout))
    gaps = {g["template_id"]: g["reason"] for g in table.gaps} | GAPS
    entries = [{"template_id": k, "reason": v} for k, v in gaps.items()]
    CoreTable(templates.values(), entries).dump(TABLE)


if __name__ == "__main__":
    main()
