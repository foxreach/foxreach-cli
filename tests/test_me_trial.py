"""`foxreach me` shows the plan trial while one is running."""
import os
import sys
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach.types import Me
from foxreach_cli.main import cli


def _me(trial):
    return Me(
        key={"name": "k", "prefix": "otr_", "scopes": ["read"]}, workspace={"id": "w", "name": "W"},
        plan={"name": "growth", "trial": trial, "limits": {}}, rate_limit={"buckets": {}}, credits={},
    )


def _run(trial):
    client = MagicMock()
    client.me.return_value = _me(trial)
    with patch("foxreach_cli.commands.me.get_client", return_value=client):
        return CliRunner().invoke(cli, ["me"])


def test_a_running_trial_gets_its_own_line():
    r = _run({"kind": "no_card", "plan": "growth", "interval": "monthly", "state": "running",
              "ends_at": "2026-11-25T12:00:00+00:00"})
    assert r.exit_code == 0, r.output
    assert "Trial:      growth (monthly, no card), ends 2026-11-25" in r.output


def test_no_trial_no_line():
    r = _run(None)
    assert r.exit_code == 0, r.output
    assert "Trial:" not in r.output
