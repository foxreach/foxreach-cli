import os, sys
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach_cli.main import cli


def test_template_gallery_publish_calls_the_sdk():
    with patch("foxreach_cli.commands.templates.get_client") as gc:
        client = MagicMock()
        client.templates.publish.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["templates", "publish", "id_1", "share_description_v", "share_category_v"])
    assert result.exit_code == 0, result.output
    client.templates.publish.assert_called_once()


def test_template_gallery_unpublish_calls_the_sdk():
    with patch("foxreach_cli.commands.templates.get_client") as gc:
        client = MagicMock()
        client.templates.unpublish.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["templates", "unpublish", "id_1"])
    assert result.exit_code == 0, result.output
    client.templates.unpublish.assert_called_once()


def test_template_gallery_clone_calls_the_sdk():
    with patch("foxreach_cli.commands.templates.get_client") as gc:
        client = MagicMock()
        client.templates.clone.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["templates", "clone", "id_1"])
    assert result.exit_code == 0, result.output
    client.templates.clone.assert_called_once()
