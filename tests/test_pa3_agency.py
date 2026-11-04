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
