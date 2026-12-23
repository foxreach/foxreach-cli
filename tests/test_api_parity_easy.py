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


def test_webhooks_get_calls_the_sdk():
    from foxreach.types import Webhook

    client, result = _run(
        "webhooks",
        lambda c: setattr(c.webhooks.get, "return_value", Webhook(id="wh_1", url="https://x.test", is_active=True, events=["*"])),
        ["webhooks", "get", "wh_1"],
    )
    assert result.exit_code == 0, result.output
    client.webhooks.get.assert_called_once_with("wh_1")


def test_block_list_get_note_and_clear_call_the_sdk():
    from foxreach.types import BlockListEntry

    entry = BlockListEntry(id="ble_1", kind="email", value="a@b.test", source="manual", note=None, created_by=None, created_at=None)

    def setup(c):
        c.block_list.get.return_value = entry
        c.block_list.update_note.return_value = entry
        c.block_list.clear.return_value = 3

    client, result = _run("block_list", setup, ["block-list", "get", "ble_1"])
    assert result.exit_code == 0, result.output
    client.block_list.get.assert_called_once_with("ble_1")
    client, result = _run("block_list", setup, ["block-list", "note", "ble_1", "hello"])
    assert result.exit_code == 0, result.output
    client.block_list.update_note.assert_called_once_with("ble_1", "hello")
    client, result = _run("block_list", setup, ["block-list", "note", "ble_1", "--clear"])
    client.block_list.update_note.assert_called_once_with("ble_1", None)
    client, result = _run("block_list", setup, ["block-list", "note", "ble_1"])
    assert result.exit_code == 1
    client, result = _run("block_list", setup, ["block-list", "clear"])
    assert result.exit_code != 0
    client.block_list.clear.assert_not_called()
    client, result = _run("block_list", setup, ["block-list", "clear", "--yes"])
    assert result.exit_code == 0, result.output
    client.block_list.clear.assert_called_once_with(confirm=True)


def test_lead_labels_get_calls_the_sdk():
    from foxreach.types import LeadLabel

    client, result = _run(
        "lead_labels",
        lambda c: setattr(c.lead_labels.get, "return_value", LeadLabel(id="ll_1", name="Hot", color="success", meaning="positive")),
        ["lead-labels", "get", "ll_1"],
    )
    assert result.exit_code == 0, result.output
    client.lead_labels.get.assert_called_once_with("ll_1")


def test_workspace_member_calls_the_sdk():
    client, result = _run(
        "team",
        lambda c: setattr(c.workspace.member, "return_value", {"id": "wsm_1", "role": "admin", "email": "a@b.test", "name": "A"}),
        ["workspace", "member", "wsm_1"],
    )
    assert result.exit_code == 0, result.output
    client.workspace.member.assert_called_once_with("wsm_1")


def test_accounts_bulk_commands_call_the_sdk_and_fail_on_partial_errors():
    from foxreach.types import BulkAccountResult, BulkAccountsResult

    ok = BulkAccountsResult(results=[BulkAccountResult(id="a", ok=True)], succeeded=1, failed=0)
    part = BulkAccountsResult(results=[BulkAccountResult(id="a", ok=True), BulkAccountResult(id="b", ok=False, error="cap")], succeeded=1, failed=1)

    def setup(res):
        def f(c):
            for name in ("bulk_enable_warmup", "bulk_disable_warmup", "bulk_pause_sending", "bulk_resume_sending"):
                getattr(c.email_accounts, name).return_value = res
        return f

    client, result = _run("accounts", setup(ok), ["accounts", "bulk-warmup-enable", "--ids", "a, b", "--restart"])
    assert result.exit_code == 0, result.output
    client.email_accounts.bulk_enable_warmup.assert_called_once_with(["a", "b"], restart=True)
    client, result = _run("accounts", setup(ok), ["accounts", "bulk-warmup-disable", "--ids", "a"])
    client.email_accounts.bulk_disable_warmup.assert_called_once_with(["a"])
    client, result = _run("accounts", setup(ok), ["accounts", "bulk-pause", "--ids", "a", "--reason", "x"])
    client.email_accounts.bulk_pause_sending.assert_called_once_with(["a"], reason="x")
    client, result = _run("accounts", setup(ok), ["accounts", "bulk-resume", "--ids", "a"])
    client.email_accounts.bulk_resume_sending.assert_called_once_with(["a"])
    client, result = _run("accounts", setup(part), ["accounts", "bulk-pause", "--ids", "a,b"])
    assert result.exit_code == 1 and "failed: cap" in result.output


def test_accounts_health_ids_calls_the_bulk_method():
    client, result = _run(
        "accounts",
        lambda c: setattr(c.email_accounts.health_bulk, "return_value", {"accounts": [{"id": "a", "health_score": 90}], "not_found": ["b"]}),
        ["accounts", "health", "--ids", "a,b"],
    )
    assert result.exit_code == 0, result.output
    client.email_accounts.health_bulk.assert_called_once_with(["a", "b"])
    assert "b  not found" in result.output
    client, result = _run("accounts", lambda c: None, ["accounts", "health"])
    assert result.exit_code == 1


def test_campaigns_leads_export_prints_or_writes_the_csv(tmp_path):
    client, result = _run(
        "campaigns",
        lambda c: setattr(c.campaigns.export_leads, "return_value", "Email\na@b.test\n"),
        ["campaigns", "leads-export", "c1", "--status", "replied", "--tag-match", "all"],
    )
    assert result.exit_code == 0, result.output
    assert "a@b.test" in result.output
    client.campaigns.export_leads.assert_called_once_with("c1", status="replied", search=None, tags=None, tag_match="all")
    target = tmp_path / "out.csv"
    client, result = _run("campaigns", lambda c: setattr(c.campaigns.export_leads, "return_value", "Email\n"), ["campaigns", "leads-export", "c1", "-o", str(target)])
    assert result.exit_code == 0 and target.read_text() == "Email\n"


def test_campaigns_list_lead_email_and_count():
    client, result = _run(
        "campaigns",
        lambda c: setattr(c.campaigns.count, "return_value", {"total": 2, "active": 1, "by_status": {"draft": 1, "active": 1}}),
        ["campaigns", "count"],
    )
    assert result.exit_code == 0 and "Total: 2" in result.output and "draft: 1" in result.output
    client, result = _run("campaigns", lambda c: setattr(c.campaigns.list, "return_value", MagicMock(data=[], meta=MagicMock())), ["campaigns", "list", "--lead-email", "a@b.test"])
    assert result.exit_code == 0
    assert client.campaigns.list.call_args.kwargs["lead_email"] == "a@b.test"


def test_analytics_campaigns_passes_ids_and_prints_rows():
    rec = {"id": "c1", "name": "Q1", "sent": 10, "replied": 1, "reply_rate": 10.0, "open_rate": None}
    client, result = _run(
        "analytics",
        lambda c: setattr(c.analytics.campaigns, "return_value", {"campaigns": [rec], "not_found": ["zz"]}),
        ["analytics", "campaigns", "--ids", "c1,zz"],
    )
    assert result.exit_code == 0, result.output
    client.analytics.campaigns.assert_called_once_with("c1,zz")
    assert "c1  Q1" in result.output and "not found: zz" in result.output


def test_inbox_unread_count_prints_the_number():
    client, result = _run("inbox", lambda c: setattr(c.inbox.unread_count, "return_value", 7), ["inbox", "unread-count"])
    assert result.exit_code == 0 and result.output.strip() == "7"


def test_agency_team_commands_call_the_sdk():
    client, result = _run("agency", lambda c: setattr(c.agency.invite_team_member, "return_value", {"id": "am1"}),
                          ["agency", "team", "invite", "x@y.test", "--role", "manager", "--workspace", "w1"])
    assert result.exit_code == 0, result.output
    client.agency.invite_team_member.assert_called_once_with("x@y.test", role="manager", workspace_ids=["w1"])
    client, result = _run("agency", lambda c: setattr(c.agency.remove_team_member, "return_value", {"id": "am1", "removed": True}),
                          ["agency", "team", "remove", "am1"])
    assert result.exit_code == 0
    client.agency.remove_team_member.assert_called_once_with("am1")
    client, result = _run("agency", lambda c: None, ["agency", "team", "update", "am1", "--role", "member"])
    assert result.exit_code == 0
    client.agency.update_team_member.assert_called_once_with("am1", role="member", workspace_ids=None)
    client, result = _run("agency", lambda c: None, ["agency", "team", "list"])
    assert result.exit_code == 0
    client.agency.list_team.assert_called_once_with()


def test_workspaces_delete_needs_yes_and_create_prints_the_id():
    client, result = _run("workspaces", lambda c: None, ["workspaces", "delete", "w1"])
    assert result.exit_code == 1
    client.workspaces.delete.assert_not_called()
    client, result = _run("workspaces", lambda c: setattr(c.workspaces.delete, "return_value", {"id": "w1", "deleted": True}),
                          ["workspaces", "delete", "w1", "--yes"])
    assert result.exit_code == 0, result.output
    client.workspaces.delete.assert_called_once_with("w1", confirm=True)
    client, result = _run("workspaces", lambda c: setattr(c.workspaces.create, "return_value", {"id": "w2", "name": "Acme"}),
                          ["workspaces", "create", "Acme"])
    assert result.exit_code == 0 and "w2" in result.output


def test_events_get_prints_the_event():
    client, result = _run("events", lambda c: setattr(c.events.get, "return_value", {"id": "e1", "type": "lead.created"}), ["events", "get", "e1"])
    assert result.exit_code == 0 and "lead.created" in result.output
    client.events.get.assert_called_once_with("e1")
