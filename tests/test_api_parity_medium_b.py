import os, sys
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach_cli.main import cli


def _run(module, setup, args):
    with patch(f"foxreach_cli.commands.{module}.get_client") as gc:
        client = MagicMock()
        setup(client)
        gc.return_value = client
        result = CliRunner().invoke(cli, args)
    return client, result


def _job(status="completed"):
    return MagicMock(status=status, result={"updated": 2})


def test_leads_bulk_assign_and_unassign_call_the_sdk():
    client, result = _run("leads", lambda c: setattr(c.leads, "bulk_assign", MagicMock(return_value=_job())),
                          ["leads", "bulk-assign", "--owner", "u1", "--lead-id", "l1", "--lead-id", "l2"])
    assert result.exit_code == 0, result.output
    client.leads.bulk_assign.assert_called_once_with("u1", lead_ids=["l1", "l2"])
    client, result = _run("leads", lambda c: setattr(c.leads, "bulk_assign", MagicMock(return_value=_job())),
                          ["leads", "bulk-assign", "--unassign", "--filter-status", "active"])
    assert result.exit_code == 0, result.output
    client.leads.bulk_assign.assert_called_once_with(None, filter={"status": "active"})


def test_leads_bulk_assign_needs_exactly_one_of_owner_or_unassign():
    client, result = _run("leads", lambda c: None, ["leads", "bulk-assign", "--lead-id", "l1"])
    assert result.exit_code == 1
    client, result = _run("leads", lambda c: None, ["leads", "bulk-assign", "--owner", "u1", "--unassign", "--lead-id", "l1"])
    assert result.exit_code == 1
    client.leads.bulk_assign.assert_not_called()


def test_leads_list_owner_option_is_passed():
    def setup(c):
        c.leads.list.return_value = MagicMock(data=[], meta=MagicMock(total=0, next_cursor=None))
    client, result = _run("leads", setup, ["leads", "list", "--owner", "u1", "--json"])
    assert client.leads.list.call_args.kwargs["owner_user_id"] == "u1"


def test_lead_lists_commands_call_the_sdk():
    client, result = _run("lead_lists", lambda c: setattr(c.lead_lists, "add_leads", MagicMock(return_value=_job())),
                          ["lead-lists", "add", "t1", "--lead-id", "l1"])
    assert result.exit_code == 0, result.output
    client.lead_lists.add_leads.assert_called_once_with("t1", lead_ids=["l1"])
    client, result = _run("lead_lists", lambda c: setattr(c.lead_lists, "remove_leads", MagicMock(return_value=_job())),
                          ["lead-lists", "remove", "t1", "--filter-tags", "old"])
    assert result.exit_code == 0, result.output
    client.lead_lists.remove_leads.assert_called_once_with("t1", filter={"tags": "old"})
    client, result = _run("lead_lists", lambda c: setattr(c.lead_lists, "verification_stats", MagicMock(return_value={"total": 3})),
                          ["lead-lists", "verification-stats", "t1"])
    assert result.exit_code == 0 and "3" in result.output
    client, result = _run("lead_lists", lambda c: setattr(c.lead_lists, "create", MagicMock(return_value={"id": "t2", "name": "warm"})),
                          ["lead-lists", "create", "Warm", "--color", "#112233"])
    assert result.exit_code == 0, result.output
    client.lead_lists.create.assert_called_once_with("Warm", color="#112233")
    client, result = _run("lead_lists", lambda c: None, ["lead-lists", "delete", "t1", "--yes"])
    client.lead_lists.delete.assert_called_once_with("t1")


def test_leads_merge_confirms_then_calls_the_sdk():
    client, result = _run("leads", lambda c: setattr(c.leads, "merge", MagicMock(return_value={"moved": {"campaign_leads": 2}, "dropped": {"campaign_leads": 1}})),
                          ["leads", "merge", "p1", "s1", "--yes"])
    assert result.exit_code == 0, result.output
    client.leads.merge.assert_called_once_with("p1", "s1")
    client, result = _run("leads", lambda c: None, ["leads", "merge", "p1", "s1"])
    assert result.exit_code != 0
    client.leads.merge.assert_not_called()


def test_accounts_move_calls_the_sdk_and_exits_nonzero_on_a_failure():
    ok = {"results": [{"id": "a1", "ok": True, "tags_dropped": ["batch"]}], "succeeded": 1, "failed": 0}
    client, result = _run("accounts", lambda c: setattr(c.email_accounts, "move", MagicMock(return_value=ok)),
                          ["accounts", "move", "--ids", "a1,a2", "--to", "ws2"])
    assert result.exit_code == 0 and "batch" in result.output, result.output
    client.email_accounts.move.assert_called_once_with(["a1", "a2"], "ws2")
    bad = {"results": [{"id": "a1", "ok": False, "error": "nope"}], "succeeded": 0, "failed": 1}
    client, result = _run("accounts", lambda c: setattr(c.email_accounts, "move", MagicMock(return_value=bad)),
                          ["accounts", "move", "--ids", "a1", "--to", "ws2"])
    assert result.exit_code == 1
