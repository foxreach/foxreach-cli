import os, sys
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach_cli.main import cli


def test_warmup_tags_create_tag_calls_the_sdk():
    with patch("foxreach_cli.commands.warmup.get_client") as gc:
        client = MagicMock()
        client.warmup.create_tag.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["warmup", "create-tag", "name_v"])
    assert result.exit_code == 0, result.output
    client.warmup.create_tag.assert_called_once()


def test_warmup_tags_update_tag_calls_the_sdk():
    with patch("foxreach_cli.commands.warmup.get_client") as gc:
        client = MagicMock()
        client.warmup.update_tag.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["warmup", "update-tag", "id_1"])
    assert result.exit_code == 0, result.output
    client.warmup.update_tag.assert_called_once()


def test_warmup_tags_delete_tag_calls_the_sdk():
    with patch("foxreach_cli.commands.warmup.get_client") as gc:
        client = MagicMock()
        client.warmup.delete_tag.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["warmup", "delete-tag", "id_1"])
    assert result.exit_code == 0, result.output
    client.warmup.delete_tag.assert_called_once()


def test_warmup_tags_assign_tag_calls_the_sdk():
    with patch("foxreach_cli.commands.warmup.get_client") as gc:
        client = MagicMock()
        client.warmup.assign_tag.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["warmup", "assign-tag", "id_1", "id_1"])
    assert result.exit_code == 0, result.output
    client.warmup.assign_tag.assert_called_once()


def test_warmup_tags_unassign_tag_calls_the_sdk():
    with patch("foxreach_cli.commands.warmup.get_client") as gc:
        client = MagicMock()
        client.warmup.unassign_tag.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["warmup", "unassign-tag", "id_1", "id_1"])
    assert result.exit_code == 0, result.output
    client.warmup.unassign_tag.assert_called_once()
