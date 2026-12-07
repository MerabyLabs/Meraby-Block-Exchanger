"""One click on the window's X ends the app."""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from ui.app import TacticalCommandCenter


class _Exit(Exception):
    pass


def _fake_app():
    return SimpleNamespace(
        _closing=False,
        withdraw=MagicMock(),
        update_idletasks=MagicMock(),
        destroy=MagicMock(),
        _drop_target=SimpleNamespace(disable=MagicMock()),
        _jobs=SimpleNamespace(cancel_stale=MagicMock()),
    )


def test_first_close_hides_window_and_exits_without_widget_teardown():
    app = _fake_app()
    with patch("ui.app.os._exit", side_effect=_Exit) as exit_, patch("ui.app.threading.Timer") as timer:
        with pytest.raises(_Exit):
            TacticalCommandCenter._on_close(app)
    exit_.assert_called_once_with(0)
    app.withdraw.assert_called_once()
    app._drop_target.disable.assert_called_once()
    app.destroy.assert_not_called()
    timer.return_value.start.assert_called_once()


def test_close_still_exits_when_a_teardown_step_fails():
    app = _fake_app()
    app.withdraw.side_effect = RuntimeError("tk gone")
    app._drop_target.disable.side_effect = OSError("hook gone")
    with patch("ui.app.os._exit", side_effect=_Exit) as exit_, patch("ui.app.threading.Timer"):
        with pytest.raises(_Exit):
            TacticalCommandCenter._on_close(app)
    exit_.assert_called_once_with(0)
