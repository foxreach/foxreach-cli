"""`foxreach leads list --all` walks every page with cursor pagination (roadmap P6).

The walk starts with cursor="" and follows meta.next_cursor until it is None, so a
large workspace is read in pages without deep-offset page numbers.
"""
import os
import sys
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach_cli.main import cli
from foxreach.types import Lead, PaginationMeta


def _page(ids, next_cursor):
    result = MagicMock()
    result.data = [Lead(id=i, email=f"{i}@example.com") for i in ids]
    result.meta = PaginationMeta(page=1, page_size=2, total=0, total_pages=0,
                                 next_cursor=next_cursor, cursor_mode=True)
    return result


def test_all_follows_next_cursor_until_the_last_page():
    client = MagicMock()
    client.leads.list.side_effect = [_page(["a", "b"], "c1"), _page(["c", "d"], "c2"), _page(["e"], None)]
    with patch("foxreach_cli.commands.leads.get_client", return_value=client):
        out = CliRunner().invoke(cli, ["leads", "list", "--all", "--limit", "2", "--json"])
    assert out.exit_code == 0, out.output
    cursors = [c.kwargs["cursor"] for c in client.leads.list.call_args_list]
    assert cursors == ["", "c1", "c2"]
    assert all(c.kwargs["page_size"] == 2 for c in client.leads.list.call_args_list)
    import json
    body = json.loads(out.output)
    assert [l["id"] for l in body["data"]] == ["a", "b", "c", "d", "e"]


def test_without_all_the_page_mode_call_is_unchanged():
    client = MagicMock()
    result = MagicMock()
    result.data = []
    result.meta = PaginationMeta(page=2, page_size=50, total=0, total_pages=0)
    client.leads.list.return_value = result
    with patch("foxreach_cli.commands.leads.get_client", return_value=client):
        out = CliRunner().invoke(cli, ["leads", "list", "--page", "2"])
    assert out.exit_code == 0, out.output
    assert client.leads.list.call_args.kwargs["page"] == 2
    assert "cursor" not in client.leads.list.call_args.kwargs
