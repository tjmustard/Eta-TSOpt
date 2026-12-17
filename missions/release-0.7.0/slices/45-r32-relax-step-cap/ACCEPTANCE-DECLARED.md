# Slice 45 item 5: the GFN2 acceptance, as declared before the first job

Fix commit `e72c013` (feature branch). Declared in the commit that follows it, before any acceptance job starts.

## Commands

Three host jobs, one per run, `TMPDIR=/var/tmp/ts-hacf`, run from `~/.hacf/ts-hacf/runs/v0.7.0/relaxfix/` (the host state root's scratch, not committed):

```sh
python3 ~/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-relaxfix-pd_oa_arcl-Me --ram-mb 4096 -- sh accept.sh pd_oa_arcl/Me
python3 ~/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-relaxfix-pd_oa_arbr-H  --ram-mb 4096 -- sh accept.sh pd_oa_arbr/H
python3 ~/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-relaxfix-pd_oa_ari-H   --ram-mb 4096 -- sh accept.sh pd_oa_ari/H
```

`accept.sh` clones the repository to `relaxfix/clone`, checks out `e72c013`, runs `uv sync --frozen`, then `uv run --frozen python -I relaxfix.py --run <run>` with `ETA_TSOPT_XTB=~/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb`. Budget 8000 gradients, 0 Hessians (a tripped budget is a setup failure; rerun as one job per stage).

- **A:** each run's two captured relaxations (probe, scan) re-run with the capture's frozen primitives, fmax, trust radius and start Hessian, at the cap read from `Subspace2NProber(mode="relaxed")._max_relax_steps` and `BracketedBisectionScanner()._max_relax_steps` (asserted equal to `eta_tsopt.scan.MAX_RELAX_STEPS`). Pass: all six converge with `n_steps <= 500`; quoted beside V1's 283, 227, 254, 209, 277, 268.
- **B:** `Subspace2NProber(mode="relaxed").probe(...)` and `BracketedBisectionScanner().scan(...)`, no `max_relax_steps` passed, from the pinned inputs as slice 36's replay built them. Pass: no relaxation fails, the scan does not stop `relaxation_failed`, every relaxation `n_steps <= 500`.
- **Refuted:** a relaxation that does not converge, or needs more than 500 steps, in A or B: stop and hand back, nothing tuned.

## Hashes

- `relaxfix.py` sha256 `7d74ae6e8ec57f04585473242a4cec1f621925be2c4571104dd873b79a021698`
- `accept.sh` sha256 `a77b0b50e7c37ee734a0943314a708b9e9de53250366affc8d3d7e318fb1deeb`
- Slice 36's pinned inputs: `sha256sum -c ../inputs.sha256` from `diagnosis3/inputs/`, 15 files, 0 mismatches (14 Dec 2026). `diagnosis3/diag3.py` sha256 `2d3bf8260c02429db384bc654f828d7179a191afdd3aed2557639ec2ab56a07a` (the script `relaxfix.py` adapts).
- Capture sha256 (`diagnosis3/out/<run>/`):
  - `out/pd_oa_arcl_Me/capture_probe.npz` `99ed9f2f6a5ce18dec9d3d98c854ade1fd69b881f7f67a0bce4e2e6ebb88fe83`
  - `out/pd_oa_arcl_Me/capture_scan.npz` `4fc2786ab68a90f069433302277b9e08bbf623dac256a31a1650df39ed3aca08`
  - `out/pd_oa_arbr_H/capture_probe.npz` `f843a681df5351861c73dfbb6c5a05f36f050f85856b0ff04bdd04393e1f6be0`
  - `out/pd_oa_arbr_H/capture_scan.npz` `80b81aa86620c14a998ece04d0718f213d3b2dbcfc4b8e57f00aecc88dcf875d`
  - `out/pd_oa_ari_H/capture_probe.npz` `6dcf581447f1a1b95ac0dd5758ba845135c02053335d8329af87acda1ea0836e`
  - `out/pd_oa_ari_H/capture_scan.npz` `a3d6ba8ff03b8a514ad2c9adf7d0c04a22544ad41d4ba744c10ff3d78774a906`
- Input list (`inputs.sha256`):
```
4fd473ef3da555f0526dd29d713a3658c86f2b34c4e7f14a30d158ae98912cec  ./pd_oa_arbr/H/band/guess.xyz
af2d4a500902f6832e26a8f4e2dce760a2d5ad1b9323f957fc1528afe4150c9e  ./pd_oa_arbr/H/band/p_relaxed.xyz
4ccf98fd23e0f3e73dcd240cecc63ae7e1e767e4915bce1152bb09654d7447c4  ./pd_oa_arbr/H/band/r_relaxed.xyz
c12611bab0781eaecb36f9a97e3b6a0be07a97948de87797cb51a0ad5c563ea5  ./pd_oa_arbr/H/route/result.json
7d790d4cac1925bff8d8d456aff57d1683a3899f398a8b84b16af074b88f18a6  ./pd_oa_arbr/H/run.json
46f5c9733ff00ec8c71923f5bc2f7fb107ffe770d769b158b6da51a614f387fa  ./pd_oa_arcl/Me/band/guess.xyz
624e8dd05f503cff60d20f5c94a0a62b8bde0281daac66d8a3061dabd31fd456  ./pd_oa_arcl/Me/band/p_relaxed.xyz
69ad77b98fb137ed5daa30fa05f01472d02bd16d3b4a43f094b564d9b441af4e  ./pd_oa_arcl/Me/band/r_relaxed.xyz
7219ae31dec0219749e998b89d933af2acd22eb4dd49c3388026b0b0a250bafe  ./pd_oa_arcl/Me/route/result.json
5b31132656175f4c42d634982de68f20e8d3d53ea6c0f0dc6724d4bb4fd2f53e  ./pd_oa_arcl/Me/run.json
21c13ae8954321b3d956ea4c302f963d90d5e624935504a2e6d7aaef4f3966ab  ./pd_oa_ari/H/band/guess.xyz
5828ccaa0105bc884ba2946f03969d8b33494ef5610c27ffb2d9eef04c6303d5  ./pd_oa_ari/H/band/p_relaxed.xyz
0a893435f0af52c237ddbca7eeaf4bb863759bd67b70ea9cf75c3582579cfb34  ./pd_oa_ari/H/band/r_relaxed.xyz
75a5272ab0cb79b8cadbfa8e64ed271f11274a2497f028b8e7858961ba4e9c7f  ./pd_oa_ari/H/route/result.json
ad7a569789c2886960fab362fdd37c6adb2933e299fda56f4610da5e75343615  ./pd_oa_ari/H/run.json
```
