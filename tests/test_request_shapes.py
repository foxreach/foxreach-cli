"""CLI flags -> exact HTTP request, for the 0.4.2 fixes.

Unlike test_commands.py these tests do not mock the SDK: each command runs a
real ``FoxReach`` client against respx, so the assertions are on the query
string and JSON body the API would receive.
"""

import json
import os
import re
import sys
from unittest.mock import patch

import httpx
import respx
from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach import FoxReach  # noqa: E402

import foxreach_cli  # noqa: E402
from foxreach_cli.main import cli  # noqa: E402

BASE = "https://api.test.io/api/v1"
PAGE = {"data": [], "meta": {"total": 0, "page": 1, "pageSize": 50, "totalPages": 0}}


def _real_client() -> FoxReach:
    return FoxReach(api_key="otr_test", base_url=BASE, max_retries=0)


def _run(module: str, args):
    with patch(f"foxreach_cli.commands.{module}.get_client", return_value=_real_client()):
        return CliRunner().invoke(cli, args)


def _query(route) -> dict:
    return dict(route.calls.last.request.url.params)


def _body(route) -> dict:
    return json.loads(route.calls.last.request.content)


@respx.mock
def test_leads_list_email_flag_sends_email_param():
    route = respx.get(f"{BASE}/leads").mock(return_value=httpx.Response(200, json=PAGE))
    result = _run("leads", ["leads", "list", "--email", "jane@example.com"])
    assert result.exit_code == 0, result.output
    assert _query(route) == {"page": "1", "pageSize": "50", "email": "jane@example.com"}


THREAD = {"data": {"id": "rpl_1", "fromEmail": "a@b.com"}}


@respx.mock
def test_inbox_get_does_not_mark_read_by_default():
    route = respx.get(f"{BASE}/inbox/threads/rpl_1").mock(return_value=httpx.Response(200, json=THREAD))
    result = _run("inbox", ["inbox", "get", "rpl_1", "--json"])
    assert result.exit_code == 0, result.output
    assert _query(route) == {}


@respx.mock
def test_inbox_get_mark_read_flag_sends_markRead():
    route = respx.get(f"{BASE}/inbox/threads/rpl_1").mock(return_value=httpx.Response(200, json=THREAD))
    result = _run("inbox", ["inbox", "get", "rpl_1", "--mark-read", "--json"])
    assert result.exit_code == 0, result.output
    assert _query(route) == {"markRead": "true"}


SEQ = {"data": {"id": "seq_1", "campaignId": "cmp_1", "stepNumber": 3, "subject": "S", "body": "B"}}


@respx.mock
def test_sequences_create_exact_body():
    route = respx.post(f"{BASE}/campaigns/cmp_1/sequences").mock(return_value=httpx.Response(200, json=SEQ))
    result = _run("sequences", [
        "sequences", "create", "--campaign", "cmp_1", "--subject", "S", "--body", "B", "--name", "Bump",
    ])
    assert result.exit_code == 0, result.output
    assert _body(route) == {"body": "B", "subject": "S", "name": "Bump", "delayDays": 1}
    assert "step 3" in result.output


def test_sequences_create_requires_subject():
    result = CliRunner().invoke(cli, ["sequences", "create", "--campaign", "cmp_1", "--body", "B"])
    assert result.exit_code == 2
    assert "--subject" in result.output


def test_sequences_create_has_no_step_option():
    result = CliRunner().invoke(cli, ["sequences", "create", "--help"])
    assert result.exit_code == 0
    assert "--step" not in result.output


TPL = {"data": {"id": "tpl_1", "name": "N", "body": "B", "category": "reply_macro", "sendAsHtml": False}}


@respx.mock
def test_templates_create_category_flag_sends_category():
    route = respx.post(f"{BASE}/templates").mock(return_value=httpx.Response(200, json=TPL))
    result = _run("templates", [
        "templates", "create", "--name", "N", "--body", "B", "--category", "reply_macro",
    ])
    assert result.exit_code == 0, result.output
    assert _body(route) == {"name": "N", "body": "B", "category": "reply_macro", "sendAsHtml": False}


@respx.mock
def test_templates_update_category_flag_sends_category():
    route = respx.patch(f"{BASE}/templates/tpl_1").mock(return_value=httpx.Response(200, json=TPL))
    result = _run("templates", ["templates", "update", "tpl_1", "--category", "reply_macro"])
    assert result.exit_code == 0, result.output
    assert _body(route) == {"category": "reply_macro"}


@respx.mock
def test_templates_get_shows_category():
    respx.get(f"{BASE}/templates/tpl_1").mock(return_value=httpx.Response(200, json=TPL))
    result = _run("templates", ["templates", "get", "tpl_1"])
    assert result.exit_code == 0, result.output
    assert "reply_macro" in result.output


def _pyproject() -> str:
    with open(os.path.join(os.path.dirname(__file__), "..", "pyproject.toml")) as fh:
        return fh.read()


def test_version_sources_agree():
    match = re.search(r'^version\s*=\s*"([^"]+)"', _pyproject(), re.MULTILINE)
    assert match is not None
    assert match.group(1) == foxreach_cli.__version__ == "0.8.0"


def test_requires_sdk_with_these_fixes():
    assert '"foxreach>=0.8.0"' in _pyproject()


JOB = {
    "id": "job_1", "type": "lead_import", "status": "completed", "progress": 100,
    "totalItems": 10, "completedItems": 10, "result": {"imported": 9}, "error": None,
    "startedAt": None, "completedAt": None, "createdAt": "2026-11-04T09:00:00",
}


@respx.mock
def test_jobs_list_sends_filters():
    page = {"data": [JOB], "meta": {"total": 1, "page": 1, "pageSize": 10, "totalPages": 1}}
    route = respx.get(f"{BASE}/jobs").mock(return_value=httpx.Response(200, json=page))
    result = _run("jobs", ["jobs", "list", "--type", "lead_import", "--status", "completed", "--limit", "10", "--json"])
    assert result.exit_code == 0, result.output
    assert _query(route) == {"page": "1", "pageSize": "10", "type": "lead_import", "status": "completed"}
    assert json.loads(result.output)["data"][0]["total_items"] == 10


@respx.mock
def test_jobs_get_hits_job_path():
    route = respx.get(f"{BASE}/jobs/job_1").mock(return_value=httpx.Response(200, json={"data": JOB}))
    result = _run("jobs", ["jobs", "get", "job_1", "--json"])
    assert result.exit_code == 0, result.output
    assert route.called
    assert json.loads(result.output)["result"] == {"imported": 9}


ME = {"data": {
    "key": {"id": "k1", "name": "CRM", "prefix": "otr_ab12", "scopes": ["read"]},
    "workspace": {"id": "ws1", "name": "Acme"},
    "plan": {"name": "starter", "limits": {}},
    "rateLimit": {"scope": "workspace", "buckets": {"poll": {"limitPerMinute": 600}, "read": {"limitPerMinute": 300}}},
    "credits": {"verification": {"balance": 5, "expiresAt": None}, "leadFinder": {"balance": 7, "expiresAt": None}},
}}


@respx.mock
def test_me_hits_me_path_and_prints_summary():
    route = respx.get(f"{BASE}/me").mock(return_value=httpx.Response(200, json=ME))
    result = _run("me", ["me"])
    assert result.exit_code == 0, result.output
    assert route.called
    assert "Acme" in result.output and "starter" in result.output and "poll: 600" in result.output and "read: 300" in result.output


@respx.mock
def test_copy_judge_posts_the_draft():
    route = respx.post(f"{BASE}/copy/judge").mock(
        return_value=httpx.Response(200, json={"data": {"verdict": {"score": 88, "placement": "inbox", "summary": "ok", "flags": []}}})
    )
    result = _run("copy", ["copy", "judge", "--subject", "Hi", "--body", "Hello there"])
    assert result.exit_code == 0, result.output
    assert json.loads(route.calls.last.request.content) == {
        "subject": "Hi", "body": "Hello there", "sendAsHtml": False, "stepNumber": 1,
    }
    assert "88/100" in result.output


@respx.mock
def test_inbox_drafts_send_hits_the_draft_send_route():
    route = respx.post(f"{BASE}/inbox/threads/r1/draft/send").mock(
        return_value=httpx.Response(200, json={"data": {"success": True, "messageId": "<m@x>", "alreadySent": False}})
    )
    result = _run("inbox", ["inbox", "drafts", "send", "r1"])
    assert result.exit_code == 0, result.output
    assert route.called and "Sent" in result.output


@respx.mock
def test_inbox_drafts_list_passes_filters():
    route = respx.get(f"{BASE}/inbox/drafts").mock(return_value=httpx.Response(200, json=PAGE))
    result = _run("inbox", ["inbox", "drafts", "list", "--campaign", "c1", "--category", "interested"])
    assert result.exit_code == 0, result.output
    assert _query(route)["campaignId"] == "c1" and _query(route)["category"] == "interested"


@respx.mock
def test_inbox_bulk_update_sends_ids_and_only_set_fields():
    route = respx.post(f"{BASE}/inbox/threads/bulk-update").mock(
        return_value=httpx.Response(200, json={"data": {"updated": 2}})
    )
    result = _run("inbox", ["inbox", "bulk-update", "r1", "r2", "--read", "--category", "interested"])
    assert result.exit_code == 0, result.output
    assert _body(route) == {"ids": ["r1", "r2"], "isRead": True, "category": "interested"}
    assert "Updated 2" in result.output


@respx.mock
def test_inbox_mark_all_read_and_notes_and_sent():
    route = respx.post(f"{BASE}/inbox/mark-all-read").mock(return_value=httpx.Response(200, json={"data": {"updated": 5}}))
    result = _run("inbox", ["inbox", "mark-all-read", "--category", "bounce"])
    assert result.exit_code == 0 and _body(route) == {"category": "bounce"}
    note = respx.post(f"{BASE}/inbox/threads/r1/notes").mock(return_value=httpx.Response(200, json={"data": {"id": "n1"}}))
    result = _run("inbox", ["inbox", "notes", "add", "r1", "--content", "call him"])
    assert result.exit_code == 0 and _body(note) == {"content": "call him"}
    sent = respx.get(f"{BASE}/inbox/sent").mock(return_value=httpx.Response(200, json=PAGE))
    result = _run("inbox", ["inbox", "sent", "--campaign", "c1", "--search", "acme"])
    assert result.exit_code == 0 and _query(sent)["campaignId"] == "c1" and _query(sent)["search"] == "acme"


@respx.mock
def test_webhooks_test_and_deliveries_and_events_list():
    route = respx.post(f"{BASE}/webhooks/w1/test").mock(
        return_value=httpx.Response(200, json={"data": {"success": True, "statusCode": 200, "durationMs": 9}})
    )
    result = _run("webhooks", ["webhooks", "test", "w1"])
    assert result.exit_code == 0 and route.called and "HTTP 200" in result.output
    failed = respx.post(f"{BASE}/webhooks/w2/test").mock(
        return_value=httpx.Response(200, json={"data": {"success": False, "statusCode": None, "error": "Could not connect to the endpoint."}})
    )
    result = _run("webhooks", ["webhooks", "test", "w2"])
    assert result.exit_code == 1 and failed.called
    deliveries = respx.get(f"{BASE}/webhooks/w1/deliveries").mock(return_value=httpx.Response(200, json=PAGE))
    result = _run("webhooks", ["webhooks", "deliveries", "w1", "--status", "failed"])
    assert result.exit_code == 0 and _query(deliveries)["status"] == "failed"
    events = respx.get(f"{BASE}/events").mock(return_value=httpx.Response(200, json=PAGE))
    result = _run("events", ["events", "list", "--type", "lead.created", "--from", "2026-11-01T00:00:00Z"])
    assert result.exit_code == 0
    assert _query(events)["type"] == "lead.created" and _query(events)["startDate"] == "2026-11-01T00:00:00Z"


@respx.mock
def test_workspace_invite_and_api_keys_create_send_the_right_bodies():
    invite = respx.post(f"{BASE}/workspace/members/invite").mock(
        return_value=httpx.Response(200, json={"data": {"id": "wsi_1", "email": "a@x.com", "role": "admin"}})
    )
    result = _run("team", ["workspace", "invite", "a@x.com", "--role", "admin"])
    assert result.exit_code == 0, result.output
    assert _body(invite) == {"email": "a@x.com", "role": "admin"}
    key = respx.post(f"{BASE}/api-keys").mock(
        return_value=httpx.Response(200, json={"data": {"id": "k1", "name": "ci", "scopes": ["read"], "key": "otr_secret"}})
    )
    result = _run("team", ["api-keys", "create", "ci", "--scope", "read"])
    assert result.exit_code == 0, result.output
    assert _body(key) == {"name": "ci", "scopes": ["read"]}
    assert "otr_secret" in result.output
    revoke = respx.delete(f"{BASE}/api-keys/k1").mock(return_value=httpx.Response(200, json={"data": {"id": "k1", "revoked": True}}))
    result = _run("team", ["api-keys", "revoke", "k1", "--yes"])
    assert result.exit_code == 0 and revoke.called
    defaults = respx.patch(f"{BASE}/workspace/defaults").mock(return_value=httpx.Response(200, json={"data": {"daily_limit": 40}}))
    result = _run("team", ["workspace", "defaults", "--daily-limit", "40"])
    assert result.exit_code == 0 and _body(defaults) == {"dailyLimit": 40}


@respx.mock
def test_workspace_infra_issues_reads_the_list():
    route = respx.get(f"{BASE}/workspace/infra-issues").mock(return_value=httpx.Response(200, json={"data": [
        {"severity": "warning", "title": "Your sending IP changed", "message": "m", "howToFix": "Start slow."}]}))
    result = _run("team", ["workspace", "infra-issues"])
    assert result.exit_code == 0 and route.called
    assert "Your sending IP changed" in result.output
