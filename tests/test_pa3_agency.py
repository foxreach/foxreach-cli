import os, sys
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach_cli.main import cli


def test_agency_overview_calls_the_sdk():
    with patch("foxreach_cli.commands.agency.get_client") as gc:
        client = MagicMock()
        client.agency.overview.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["agency", "overview"])
    assert result.exit_code == 0, result.output
    client.agency.overview.assert_called_once()


def test_agency_clients_calls_the_sdk():
    with patch("foxreach_cli.commands.agency.get_client") as gc:
        client = MagicMock()
        client.agency.list_clients.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["agency", "clients"])
    assert result.exit_code == 0, result.output
    client.agency.list_clients.assert_called_once()


def test_agency_create_client_calls_the_sdk():
    with patch("foxreach_cli.commands.agency.get_client") as gc:
        client = MagicMock()
        client.agency.create_client.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["agency", "create-client", "name_v"])
    assert result.exit_code == 0, result.output
    client.agency.create_client.assert_called_once()


def test_agency_rename_client_calls_the_sdk():
    with patch("foxreach_cli.commands.agency.get_client") as gc:
        client = MagicMock()
        client.agency.rename_client.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["agency", "rename-client", "id_1", "name_v"])
    assert result.exit_code == 0, result.output
    client.agency.rename_client.assert_called_once()


def test_agency_set_send_cap_calls_the_sdk():
    with patch("foxreach_cli.commands.agency.get_client") as gc:
        client = MagicMock()
        client.agency.set_client_send_cap.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["agency", "set-send-cap", "id_1", "4000"])
        removed = CliRunner().invoke(cli, ["agency", "set-send-cap", "id_1", "--remove"])
        neither = CliRunner().invoke(cli, ["agency", "set-send-cap", "id_1"])
    assert result.exit_code == 0, result.output
    assert removed.exit_code == 0, removed.output
    assert neither.exit_code == 1
    assert [c.args for c in client.agency.set_client_send_cap.call_args_list] == [("id_1", 4000), ("id_1", None)]


def test_agency_delete_client_calls_the_sdk():
    with patch("foxreach_cli.commands.agency.get_client") as gc:
        client = MagicMock()
        client.agency.delete_client.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["agency", "delete-client", "id_1"])
    assert result.exit_code == 0, result.output
    client.agency.delete_client.assert_called_once()


def test_agency_branding_calls_the_sdk():
    with patch("foxreach_cli.commands.agency.get_client") as gc:
        client = MagicMock()
        client.agency.get_branding.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["agency", "branding"])
    assert result.exit_code == 0, result.output
    client.agency.get_branding.assert_called_once()


def test_agency_set_branding_calls_the_sdk():
    with patch("foxreach_cli.commands.agency.get_client") as gc:
        client = MagicMock()
        client.agency.update_branding.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["agency", "set-branding"])
    assert result.exit_code == 0, result.output
    client.agency.update_branding.assert_called_once()


def _run_team(args, method):
    with patch("foxreach_cli.commands.agency.get_client") as gc:
        client = MagicMock()
        getattr(client.agency, method).return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["agency", *args])
    assert result.exit_code == 0, result.output
    return getattr(client.agency, method)


def test_agency_team_calls_the_sdk():
    _run_team(["team", "list"], "list_team").assert_called_once_with()


def test_agency_team_invites_calls_the_sdk():
    _run_team(["team", "invites"], "list_team_invites").assert_called_once_with()


def test_agency_team_invite_calls_the_sdk():
    m = _run_team(["team", "invite", "a@b.co", "--role", "manager", "--workspace", "ws_1", "--workspace", "ws_2"], "invite_team_member")
    m.assert_called_once_with("a@b.co", role="manager", workspace_ids=["ws_1", "ws_2"])


def test_agency_update_member_without_workspaces_keeps_the_set():
    m = _run_team(["team", "update", "id_1", "--role", "member"], "update_team_member")
    m.assert_called_once_with("id_1", role="member", workspace_ids=None)


def test_agency_remove_member_calls_the_sdk():
    _run_team(["team", "remove", "id_1"], "remove_team_member").assert_called_once_with("id_1")


def test_agency_cancel_invite_calls_the_sdk():
    _run_team(["team", "cancel-invite", "a@b.co"], "cancel_team_invite").assert_called_once_with("a@b.co")


def _inbox_page():
    from foxreach.types import PaginationMeta
    page = MagicMock()
    page.data = [{"id": "r1", "workspace_name": "Acme", "from_email": "a@b.co", "category": "interested", "is_read": False}]
    page.meta = PaginationMeta(page=1, page_size=10, total=1, total_pages=1)
    return page


def test_agency_inbox_passes_filters_to_the_sdk():
    with patch("foxreach_cli.commands.agency.get_client") as gc:
        client = MagicMock()
        client.agency.list_inbox.return_value = _inbox_page()
        gc.return_value = client
        result = CliRunner().invoke(cli, ["agency", "inbox", "--page", "2", "--page-size", "10", "--client", "ws_1", "--category", "interested", "--unread", "--json"])
    assert result.exit_code == 0, result.output
    client.agency.list_inbox.assert_called_once_with(page=2, page_size=10, workspace_id="ws_1", category="interested", unread=True)
    assert '"id": "r1"' in result.output


def test_agency_inbox_defaults_and_table():
    with patch("foxreach_cli.commands.agency.get_client") as gc:
        client = MagicMock()
        client.agency.list_inbox.return_value = _inbox_page()
        gc.return_value = client
        result = CliRunner().invoke(cli, ["agency", "inbox"])
        bad = CliRunner().invoke(cli, ["agency", "inbox", "--category", "warmup"])
    assert result.exit_code == 0, result.output
    client.agency.list_inbox.assert_called_once_with(page=1, page_size=25, workspace_id=None, category=None, unread=None)
    assert "Acme" in result.output
    assert bad.exit_code == 2
