import os, sys
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach_cli.main import cli


def test_lead_finder_create_list_calls_the_sdk():
    with patch("foxreach_cli.commands.lead_finder.get_client") as gc:
        client = MagicMock()
        client.lead_finder.create_list.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["lead-finder", "create-list", "name_v", "kind_v"])
    assert result.exit_code == 0, result.output
    client.lead_finder.create_list.assert_called_once()


def test_lead_finder_get_list_calls_the_sdk():
    with patch("foxreach_cli.commands.lead_finder.get_client") as gc:
        client = MagicMock()
        client.lead_finder.get_list.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["lead-finder", "get-list", "id_1"])
    assert result.exit_code == 0, result.output
    client.lead_finder.get_list.assert_called_once()


def test_lead_finder_rename_list_calls_the_sdk():
    with patch("foxreach_cli.commands.lead_finder.get_client") as gc:
        client = MagicMock()
        client.lead_finder.rename_list.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["lead-finder", "rename-list", "id_1", "name_v"])
    assert result.exit_code == 0, result.output
    client.lead_finder.rename_list.assert_called_once()


def test_lead_finder_delete_list_calls_the_sdk():
    with patch("foxreach_cli.commands.lead_finder.get_client") as gc:
        client = MagicMock()
        client.lead_finder.delete_list.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["lead-finder", "delete-list", "id_1"])
    assert result.exit_code == 0, result.output
    client.lead_finder.delete_list.assert_called_once()


def test_lead_finder_list_items_calls_the_sdk():
    with patch("foxreach_cli.commands.lead_finder.get_client") as gc:
        client = MagicMock()
        client.lead_finder.list_items.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["lead-finder", "list-items", "id_1"])
    assert result.exit_code == 0, result.output
    client.lead_finder.list_items.assert_called_once()


def test_lead_finder_add_items_calls_the_sdk():
    with patch("foxreach_cli.commands.lead_finder.get_client") as gc:
        client = MagicMock()
        client.lead_finder.add_items.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["lead-finder", "add-items", "id_1", "items_v"])
    assert result.exit_code == 0, result.output
    client.lead_finder.add_items.assert_called_once()


def test_lead_finder_remove_items_calls_the_sdk():
    with patch("foxreach_cli.commands.lead_finder.get_client") as gc:
        client = MagicMock()
        client.lead_finder.remove_items.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["lead-finder", "remove-items", "id_1", "keys_v"])
    assert result.exit_code == 0, result.output
    client.lead_finder.remove_items.assert_called_once()


def test_lead_finder_reveal_list_calls_the_sdk():
    with patch("foxreach_cli.commands.lead_finder.get_client") as gc:
        client = MagicMock()
        client.lead_finder.reveal_list.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["lead-finder", "reveal-list", "id_1", "keys_v"])
    assert result.exit_code == 0, result.output
    client.lead_finder.reveal_list.assert_called_once()


def test_lead_finder_add_list_to_leads_calls_the_sdk():
    with patch("foxreach_cli.commands.lead_finder.get_client") as gc:
        client = MagicMock()
        client.lead_finder.add_list_to_leads.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["lead-finder", "add-list-to-leads", "id_1"])
    assert result.exit_code == 0, result.output
    client.lead_finder.add_list_to_leads.assert_called_once()


def test_lead_finder_export_list_calls_the_sdk():
    with patch("foxreach_cli.commands.lead_finder.get_client") as gc:
        client = MagicMock()
        client.lead_finder.export_list.return_value = "csv"
        gc.return_value = client
        result = CliRunner().invoke(cli, ["lead-finder", "export-list", "id_1"])
    assert result.exit_code == 0, result.output
    client.lead_finder.export_list.assert_called_once()


def test_lead_finder_create_saved_search_calls_the_sdk():
    with patch("foxreach_cli.commands.lead_finder.get_client") as gc:
        client = MagicMock()
        client.lead_finder.create_saved_search.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["lead-finder", "create-saved-search", "name_v", "kind_v"])
    assert result.exit_code == 0, result.output
    client.lead_finder.create_saved_search.assert_called_once()


def test_lead_finder_get_saved_search_calls_the_sdk():
    with patch("foxreach_cli.commands.lead_finder.get_client") as gc:
        client = MagicMock()
        client.lead_finder.get_saved_search.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["lead-finder", "get-saved-search", "id_1"])
    assert result.exit_code == 0, result.output
    client.lead_finder.get_saved_search.assert_called_once()


def test_lead_finder_update_saved_search_calls_the_sdk():
    with patch("foxreach_cli.commands.lead_finder.get_client") as gc:
        client = MagicMock()
        client.lead_finder.update_saved_search.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["lead-finder", "update-saved-search", "id_1"])
    assert result.exit_code == 0, result.output
    client.lead_finder.update_saved_search.assert_called_once()


def test_lead_finder_delete_saved_search_calls_the_sdk():
    with patch("foxreach_cli.commands.lead_finder.get_client") as gc:
        client = MagicMock()
        client.lead_finder.delete_saved_search.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["lead-finder", "delete-saved-search", "id_1"])
    assert result.exit_code == 0, result.output
    client.lead_finder.delete_saved_search.assert_called_once()


def test_lead_finder_run_saved_search_calls_the_sdk():
    with patch("foxreach_cli.commands.lead_finder.get_client") as gc:
        client = MagicMock()
        client.lead_finder.run_saved_search.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["lead-finder", "run-saved-search", "id_1"])
    assert result.exit_code == 0, result.output
    client.lead_finder.run_saved_search.assert_called_once()
