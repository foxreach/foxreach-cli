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


def test_events_summary_commands_call_the_sdk():
    client, result = _run("events", lambda c: setattr(c.events.summary, "return_value", {"events": {"total": 7}}),
                          ["events", "summary", "--from", "2026-12-01T00:00:00Z"])
    assert result.exit_code == 0 and "7" in result.output
    client.events.summary.assert_called_once_with(start_date="2026-12-01T00:00:00Z", end_date=None)
    client, result = _run("events", lambda c: setattr(c.events.summary_by_date, "return_value", {"days": []}),
                          ["events", "summary-by-date"])
    assert result.exit_code == 0
    client.events.summary_by_date.assert_called_once_with(start_date=None, end_date=None)


def test_verification_check_calls_the_sdk():
    client, result = _run("verification", lambda c: setattr(c.verification.get, "return_value", {"email": "a@b.com", "quality": "good"}),
                          ["verification", "check", "a@b.com"])
    assert result.exit_code == 0 and "good" in result.output
    client.verification.get.assert_called_once_with("a@b.com")


def test_campaigns_sending_status_prints_the_reasons():
    payload = {"status": "active", "can_send_now": False, "blocking_reasons": [{"code": "outside_sending_window", "detail": "closed"}]}
    client, result = _run("campaigns", lambda c: setattr(c.campaigns.sending_status, "return_value", payload), ["campaigns", "sending-status", "c1"])
    assert result.exit_code == 0 and "outside_sending_window" in result.output
    client.campaigns.sending_status.assert_called_once_with("c1")


def test_campaigns_export_writes_a_camel_case_document_and_import_reads_it(tmp_path):
    from types import SimpleNamespace

    doc = {"format": "foxreach.campaign", "version": 1, "campaign": {"name": "X", "sending_days": [1], "sequences": []}}
    out = tmp_path / "c.json"
    client, result = _run("campaigns", lambda c: setattr(c.campaigns.export, "return_value", doc),
                          ["campaigns", "export", "c1", "--out", str(out)])
    assert result.exit_code == 0, result.output
    assert '"sendingDays"' in out.read_text()
    client, result = _run("campaigns", lambda c: setattr(c.campaigns.import_campaign, "return_value", SimpleNamespace(id="c2", name="New")),
                          ["campaigns", "import", str(out), "--name", "New"])
    assert result.exit_code == 0 and "c2" in result.output
    sent = client.campaigns.import_campaign.call_args
    assert sent.args[0]["campaign"]["sendingDays"] == [1] and sent.kwargs["name"] == "New"


def test_tags_assign_and_delete_call_the_sdk():
    client, result = _run("tags", lambda c: setattr(c.tags.assign, "return_value", {"assigned": 1, "matched": 2, "not_found": ["x"]}),
                          ["tags", "assign", "campaign", "--tags", "t1,t2", "--ids", "c1,c2"])
    assert result.exit_code == 0 and "Not found: x" in result.output
    client.tags.assign.assert_called_once_with(["t1", "t2"], "campaign", ["c1", "c2"])
    client, result = _run("tags", lambda c: None, ["tags", "delete", "t1"], )
    assert result.exit_code != 0
    client, result = _run("tags", lambda c: None, ["tags", "delete", "t1", "--yes"])
    assert result.exit_code == 0
    client.tags.delete.assert_called_once_with("t1")


def test_tags_create_passes_type_and_color():
    client, result = _run("tags", lambda c: setattr(c.tags.create, "return_value", {"id": "t1", "name": "vip", "type": "lead"}),
                          ["tags", "create", "VIP", "--type", "lead", "--color", "#112233"])
    assert result.exit_code == 0 and "t1" in result.output
    client.tags.create.assert_called_once_with("VIP", "lead", color="#112233")


def test_campaigns_and_accounts_list_send_tag_id_on_the_wire():
    import httpx
    import respx
    from foxreach import FoxReach

    base = "https://api.test.io/api/v1"
    page = {"data": [], "meta": {"total": 0, "page": 1, "pageSize": 50, "totalPages": 0}}
    for module, path, args in (
        ("campaigns", "campaigns", ["campaigns", "list", "--tag-id", "t1"]),
        ("accounts", "email-accounts", ["accounts", "list", "--tag-id", "t1"]),
    ):
        with respx.mock:
            route = respx.get(f"{base}/{path}").mock(return_value=httpx.Response(200, json=page))
            with patch(f"foxreach_cli.commands.{module}.get_client", return_value=FoxReach(api_key="otr_test", base_url=base, max_retries=0)):
                result = CliRunner().invoke(cli, args)
            assert result.exit_code == 0, result.output
            assert dict(route.calls.last.request.url.params)["tagId"] == "t1"


def test_lead_labels_test_calls_the_sdk():
    client, result = _run("lead_labels", lambda c: setattr(c.lead_labels.test, "return_value", {"category": "interested"}),
                          ["lead-labels", "test", "--body", "send pricing", "--from-email", "a@b.com"])
    assert result.exit_code == 0 and "interested" in result.output
    client.lead_labels.test.assert_called_once_with("send pricing", subject=None, from_email="a@b.com")


def test_campaigns_update_forwards_sending_days():
    client, result = _run("campaigns", lambda c: setattr(c.campaigns.update, "return_value", MagicMock(id="c1")),
                          ["campaigns", "update", "c1", "--sending-days", "0,6"])
    assert result.exit_code == 0, result.output
    assert client.campaigns.update.call_args.args[1].sending_days == [0, 6]


def test_campaigns_update_rejects_non_numeric_days():
    client, result = _run("campaigns", lambda c: None, ["campaigns", "update", "c1", "--sending-days", "mon"])
    assert result.exit_code == 1
    client.campaigns.update.assert_not_called()


def test_campaigns_list_sends_search_on_the_wire():
    import httpx
    import respx
    from foxreach import FoxReach

    base = "https://api.test.io/api/v1"
    page = {"data": [], "meta": {"total": 0, "page": 1, "pageSize": 50, "totalPages": 0}}
    with respx.mock:
        route = respx.get(f"{base}/campaigns").mock(return_value=httpx.Response(200, json=page))
        with patch("foxreach_cli.commands.campaigns.get_client", return_value=FoxReach(api_key="otr_test", base_url=base, max_retries=0)):
            result = CliRunner().invoke(cli, ["campaigns", "list", "--search", "SaaS"])
        assert result.exit_code == 0, result.output
        assert dict(route.calls.last.request.url.params)["search"] == "SaaS"
