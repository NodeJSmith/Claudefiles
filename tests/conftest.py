"""Shared pytest setup."""

import shutil
import socket

import pytest


def tmux_blocker() -> str | None:
    """Why a test can't start a tmux server here, or None when it can."""
    if shutil.which("tmux") is None:
        return "tmux not installed"
    # tmux talks over a unix socket, which the Claude Code sandbox blocks. CI runs these tests.
    try:
        socket.socket(socket.AF_UNIX).close()
    except OSError as exc:
        return f"unix sockets are blocked here ({exc})"
    return None


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "tmux: starts a real tmux server")


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    reason = tmux_blocker()
    if reason is None:
        return
    for item in items:
        if item.get_closest_marker("tmux"):
            item.add_marker(pytest.mark.skip(reason=reason))
