"""Unit-test session guard: TS must never pull in ``ase``."""

import sys

import pytest


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Fail the session if anything imported ``ase``."""
    if "ase" in sys.modules:
        print("\nERROR: 'ase' was imported during the test session", file=sys.stderr)
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
