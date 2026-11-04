import os, sys
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach_cli.main import cli


def test_audit_log_list_calls_the_sdk():
    with patch("foxreach_cli.commands.audit_log.get_client") as gc:
        client = MagicMock()
        client.audit_log.list.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["audit-log", "list"])
    assert result.exit_code == 0, result.output
    client.audit_log.list.assert_called_once()
