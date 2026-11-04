import os, sys
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach_cli.main import cli


def test_account_checks_test_connection_calls_the_sdk():
    with patch("foxreach_cli.commands.accounts.get_client") as gc:
        client = MagicMock()
        client.email_accounts.test_connection.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["accounts", "test-connection", "email_v", "password_v", "smtp_host_v", "imap_host_v"])
    assert result.exit_code == 0, result.output
    client.email_accounts.test_connection.assert_called_once()


def test_account_checks_check_domain_auth_calls_the_sdk():
    with patch("foxreach_cli.commands.accounts.get_client") as gc:
        client = MagicMock()
        client.email_accounts.check_domain_auth.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["accounts", "check-domain-auth", "id_1"])
    assert result.exit_code == 0, result.output
    client.email_accounts.check_domain_auth.assert_called_once()
