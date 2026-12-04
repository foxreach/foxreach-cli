"""`foxreach campaigns move-leads` calls the SDK's campaigns.move_leads (B6)."""
import os
import sys
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach_cli.main import cli


def test_move_leads_passes_target_and_ids():
    client = MagicMock()
    client.campaigns.move_leads.return_value = {"moved": 2, "already_in_target": 0, "blocked": 1, "not_in_source": 0}
    with patch("foxreach_cli.commands.campaigns.get_client", return_value=client):
        r = CliRunner().invoke(cli, ["campaigns", "move-leads", "c1", "--to", "c2", "--lead-ids", "l1, l2,l3", "--yes"])
    assert r.exit_code == 0, r.output
    client.campaigns.move_leads.assert_called_once_with("c1", "c2", ["l1", "l2", "l3"])
    assert "Moved 2" in r.output and "blocked 1" in r.output
