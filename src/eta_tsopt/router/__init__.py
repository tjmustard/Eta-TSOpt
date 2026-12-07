"""The front door: one call that picks a tier from the inputs and falls back down the cascade."""

from eta_tsopt.router.universal import UniversalTSRouter

__all__ = ["UniversalTSRouter"]
