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
    assert match.group(1) == foxreach_cli.__version__ == "0.5.0"


def test_requires_sdk_with_these_fixes():
    assert '"foxreach>=0.5.0"' in _pyproject()
