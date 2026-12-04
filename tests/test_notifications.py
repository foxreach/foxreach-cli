import os, sys
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach_cli.main import cli


def _invoke(args, setup):
    with patch("foxreach_cli.commands.notifications.get_client") as gc:
        client = MagicMock()
        setup(client)
        gc.return_value = client
        return CliRunner().invoke(cli, ["notifications", *args]), client


def test_list_passes_filters_to_the_sdk():
    result, client = _invoke(["list", "--unread", "--page-size", "5"], lambda c: setattr(c.notifications.list, "return_value", {"data": []}))
    assert result.exit_code == 0, result.output
    client.notifications.list.assert_called_once_with(page=None, page_size=5, unread=True, category=None)


def test_category_flag_and_counts_command_reach_the_sdk():
    result, client = _invoke(["list", "--category", "replies,billing"], lambda c: setattr(c.notifications.list, "return_value", {"data": []}))
    assert result.exit_code == 0, result.output
    assert client.notifications.list.call_args.kwargs["category"] == "replies,billing"
    result, client = _invoke(["counts", "--unread"], lambda c: setattr(c.notifications.category_counts, "return_value", {"data": {}}))
    assert result.exit_code == 0, result.output
    client.notifications.category_counts.assert_called_once_with(unread=True)


def test_unread_count_calls_the_sdk():
    result, client = _invoke(["unread-count"], lambda c: setattr(c.notifications.unread_count, "return_value", {"data": {"count": 0}}))
    assert result.exit_code == 0, result.output
    client.notifications.unread_count.assert_called_once()


def test_read_one_and_read_all_and_the_ambiguous_case():
    result, client = _invoke(["read", "abc"], lambda c: setattr(c.notifications.mark_read, "return_value", {"data": {"updated": 1}}))
    assert result.exit_code == 0 and client.notifications.mark_read.call_args.args == ("abc",)
    result, client = _invoke(["read", "--all"], lambda c: setattr(c.notifications.mark_all_read, "return_value", {"data": {"updated": 3}}))
    assert result.exit_code == 0 and client.notifications.mark_all_read.called
    result, client = _invoke(["read", "--all", "--category", "billing"], lambda c: setattr(c.notifications.mark_all_read, "return_value", {"data": {"updated": 1}}))
    assert result.exit_code == 0 and client.notifications.mark_all_read.call_args.kwargs == {"category": "billing"}
    result, client = _invoke(["read", "abc", "--category", "billing"], lambda c: None)
    assert result.exit_code == 1
    result, client = _invoke(["read"], lambda c: None)
    assert result.exit_code == 1 and not client.notifications.mark_read.called
