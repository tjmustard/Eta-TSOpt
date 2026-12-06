"""Unit-test session guard: TS must never pull in ``ase``."""

import socket
import sys
from typing import Any

import pytest


@pytest.fixture
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make any outgoing socket connection raise ``RuntimeError``.

    Not autouse: a module opts in with ``pytestmark = pytest.mark.usefixtures("no_network")``.
    """

    def _blocked(*args: Any, **kwargs: Any) -> None:
        raise RuntimeError("network disabled in unit tests")

    monkeypatch.setattr(socket.socket, "connect", _blocked)
    monkeypatch.setattr(socket, "create_connection", _blocked)


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Fail the session if anything imported ``ase``."""
    if "ase" in sys.modules:
        print("\nERROR: 'ase' was imported during the test session", file=sys.stderr)
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
