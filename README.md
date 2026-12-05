# Eta-TSOpt

Eta-TSOpt ("TS") is a transition-state search library: guess generation, saddle-point
optimization and benchmarking. It is a sister library of
[Eta-RxnCat](https://github.com/tjmustard/Eta-RxnCat), which imports it, and it keeps its
molecular contract and units compatible with Eta-RxnCat's.

v0.1.0 is under construction. It currently provides the core contract: `Molecule`,
`InternalPrimitive`, `EvalResult`, `TSResult`, units, elements and errors.

## Development

Requires [uv](https://docs.astral.sh/uv/) and Python 3.12 or 3.13.

```bash
uv sync
uv run pytest
```

## Licence

MIT. See [LICENSE](LICENSE).
