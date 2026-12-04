"""`foxreach campaigns approval|request-approval|approve|request-changes` and
`foxreach agency set-copy-approval` call the SDK's copy approval methods."""
import os
import sys
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach_cli.main import cli

STATE = {"required": True, "status": "approved", "up_to_date": False, "decided_by": "Dana", "decided_at": "2026-12-03", "note": None}


def _run(args, module="campaigns"):
    client = MagicMock()
    client.campaigns.get_approval.return_value = STATE
    client.campaigns.request_approval.return_value = {**STATE, "status": "pending"}
    client.campaigns.decide_approval.return_value = STATE
    client.agency.set_client_copy_approval.return_value = {"id": "ws_1", "requireCopyApproval": True}
    with patch(f"foxreach_cli.commands.{module}.get_client", return_value=client):
        r = CliRunner().invoke(cli, args)
    return client, r


def test_approval_shows_the_state():
    client, r = _run(["campaigns", "approval", "c1"])
    assert r.exit_code == 0, r.output
    client.campaigns.get_approval.assert_called_once_with("c1")
    assert "Status: approved (copy changed since)" in r.output and "Dana" in r.output


def test_request_approval_calls_the_sdk():
    client, r = _run(["campaigns", "request-approval", "c1", "--json"])
    assert r.exit_code == 0, r.output
    client.campaigns.request_approval.assert_called_once_with("c1")
    assert '"status": "pending"' in r.output


def test_approve_and_request_changes_send_the_decision():
    client, r = _run(["campaigns", "approve", "c1"])
    assert r.exit_code == 0, r.output
    client.campaigns.decide_approval.assert_called_once_with("c1", "approved", note=None)
    client, r = _run(["campaigns", "request-changes", "c1", "--note", "Shorter"])
    assert r.exit_code == 0, r.output
    client.campaigns.decide_approval.assert_called_once_with("c1", "changes_requested", note="Shorter")


def test_request_changes_needs_a_note():
    client, r = _run(["campaigns", "request-changes", "c1"])
    assert r.exit_code == 2
    client.campaigns.decide_approval.assert_not_called()


def test_agency_set_copy_approval_on_and_off():
    client, r = _run(["agency", "set-copy-approval", "ws_1", "on"], module="agency")
    assert r.exit_code == 0, r.output
    client.agency.set_client_copy_approval.assert_called_once_with("ws_1", True)
    client, r = _run(["agency", "set-copy-approval", "ws_1", "off"], module="agency")
    client.agency.set_client_copy_approval.assert_called_once_with("ws_1", False)
    _, bad = _run(["agency", "set-copy-approval", "ws_1", "maybe"], module="agency")
    assert bad.exit_code == 2
