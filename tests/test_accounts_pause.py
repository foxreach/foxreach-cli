"""`foxreach accounts pause|resume` call the SDK's pause_sending / resume_sending (B5)."""
import os
import sys
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach.types import EmailAccount, ReconnectRequest
from foxreach_cli.main import cli


def test_pause_passes_the_reason_and_resume_calls_resume():
    client = MagicMock()
    client.email_accounts.pause_sending.return_value = EmailAccount(id="cea_1", email="a@x.test",
                                                                    sending_paused_at="t", sending_paused_reason="dns")
    client.email_accounts.resume_sending.return_value = EmailAccount(id="cea_1", email="a@x.test")
    with patch("foxreach_cli.commands.accounts.get_client", return_value=client):
        r = CliRunner().invoke(cli, ["accounts", "pause", "cea_1", "--reason", "dns"])
        assert r.exit_code == 0, r.output
        client.email_accounts.pause_sending.assert_called_once_with("cea_1", reason="dns")
        r = CliRunner().invoke(cli, ["accounts", "resume", "cea_1", "--json"])
        assert r.exit_code == 0, r.output
        client.email_accounts.resume_sending.assert_called_once_with("cea_1")
        assert '"sending_paused_at": null' in r.output


def test_recheck_calls_the_sdk():
    client = MagicMock()
    client.email_accounts.recheck.return_value = {"queued": True, "account_id": "cea_1"}
    with patch("foxreach_cli.commands.accounts.get_client", return_value=client):
        r = CliRunner().invoke(cli, ["accounts", "recheck", "cea_1"])
    assert r.exit_code == 0, r.output
    client.email_accounts.recheck.assert_called_once_with("cea_1")


def test_campaigns_calls_the_sdk_and_prints_the_list():
    client = MagicMock()
    client.email_accounts.campaigns.return_value = [{"id": "cmp_1", "name": "Q4", "status": "active"}]
    with patch("foxreach_cli.commands.accounts.get_client", return_value=client):
        r = CliRunner().invoke(cli, ["accounts", "campaigns", "cea_1"])
    assert r.exit_code == 0, r.output
    client.email_accounts.campaigns.assert_called_once_with("cea_1")
    assert "Q4" in r.output


def test_reconnect_passes_new_mail_servers_only_when_given():
    client = MagicMock()
    client.email_accounts.reconnect.return_value = EmailAccount(id="cea_1", email="a@x.test")
    with patch("foxreach_cli.commands.accounts.get_client", return_value=client):
        r = CliRunner().invoke(cli, ["accounts", "reconnect", "cea_1", "--password", "p"])
        assert r.exit_code == 0, r.output
        assert client.email_accounts.reconnect.call_args.args == ("cea_1", ReconnectRequest(password="p"))
        r = CliRunner().invoke(cli, ["accounts", "reconnect", "cea_1", "--password", "p", "--smtp-host", "smtp.new.test",
                                     "--smtp-port", "465"])
        assert r.exit_code == 0, r.output
        assert client.email_accounts.reconnect.call_args.args == (
            "cea_1", ReconnectRequest(password="p", smtp_host="smtp.new.test", smtp_port=465))
