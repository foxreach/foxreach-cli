"""R4: human output is read from what the SDK really returns.

The API answers in camelCase and the SDK turns every key into snake_case, so a
command reading ``leadCount`` always found nothing. Mocked clients hid it by
returning camelCase. Here only the HTTP transport is fake: the camelCase body
goes through a real FoxReach client, so the keys are the ones a user gets.
"""
import os
import sys
from unittest.mock import patch

import httpx
import pytest
from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach import FoxReach  # noqa: E402

import foxreach_cli.output  # noqa: E402
from foxreach_cli.main import cli  # noqa: E402

PAGE = {"total": 1, "page": 1, "pageSize": 50, "totalPages": 1}
DRAFT = {"id": "rpl_1", "fromEmail": "jane@acme.com", "subject": "Re: hello", "draftReply": "Sounds good, Tuesday works.",
         "draftReplyStatus": "completed", "draftReplyAction": "reply"}


def _run(module, args, body, **kwargs):
    client = FoxReach(api_key="otr_test", base_url="https://api.test.io/api/v1", max_retries=0)
    client._http._client = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=body)))
    with patch(f"foxreach_cli.commands.{module}.get_client", return_value=client), \
            patch.object(foxreach_cli.output.console, "_width", 200):
        return CliRunner().invoke(cli, args, **kwargs)


CASES = [
    ("campaigns", ["campaigns", "count"], {"data": {"total": 3, "active": 1, "byStatus": {"draft": 2, "active": 1}}},
     ["draft: 2"]),
    ("campaigns", ["campaigns", "list-leads", "cmp_1"],
     {"data": [{"id": "cl_1", "leadId": "led_1", "email": "jane@acme.com", "status": "active"}], "meta": PAGE},
     ["led_1", "jane@acme.com", "active"]),
    ("campaigns", ["campaigns", "list-accounts", "cmp_1"],
     {"data": [{"id": "ca_1", "accountId": "acc_1", "email": "me@north.com"}]}, ["acc_1", "me@north.com"]),
    ("inbox", ["inbox", "drafts", "list"], {"data": [DRAFT], "meta": PAGE}, ["jane@acme.com", "Re: hello"]),
    ("inbox", ["inbox", "drafts", "get", "rpl_1"], {"data": DRAFT},
     ["Status:  completed", "action=reply", "Sounds good, Tuesday works."]),
    ("inbox", ["inbox", "drafts", "send", "rpl_1"],
     {"data": {"success": True, "messageId": "<m1@x>", "alreadySent": False}}, ["Sent (<m1@x>)."]),
    ("inbox", ["inbox", "drafts", "send", "rpl_1"],
     {"data": {"success": True, "messageId": "<m1@x>", "alreadySent": True}}, ["Already sent (<m1@x>)."]),
    ("copy", ["copy", "rewrite", "--subject", "S", "--body", "B"],
     {"data": {"subject": "New", "bodyText": "The rewritten body."}}, ["The rewritten body."]),
    ("analytics", ["analytics", "campaigns", "--ids", "c1,zz"],
     {"data": {"campaigns": [{"id": "c1", "name": "Q1", "sent": 10, "replied": 1, "replyRate": 10.0, "openRate": 41.5}],
               "notFound": ["zz"]}}, ["replyRate=10.0%", "openRate=41.5", "not found: zz"]),
    ("me", ["me"], {"data": {"plan": {"name": "growth", "trial": {"kind": "card", "plan": "growth", "interval": "monthly",
                                                                  "endsAt": "2026-12-30T12:00:00+00:00"}}}},
     ["ends 2026-12-30"]),
    ("lead_finder", ["lead-finder", "saved-searches"],
     {"data": {"savedSearches": [{"id": "ss_1", "name": "CTOs", "kind": "people", "lastTotal": 4321}]}}, ["ss_1", "4321"]),
    ("lead_finder", ["lead-finder", "saved-searches", "--json"],
     {"data": {"savedSearches": [{"id": "ss_1", "name": "CTOs", "kind": "people", "lastTotal": 4321}]}},
     ['"lastTotal": 4321', '"lastCount": 4321']),
]


@pytest.mark.parametrize("module, args, body, expected", CASES, ids=[" ".join(c[1][:3]) + f" {i}" for i, c in enumerate(CASES)])
def test_values_from_the_api_reach_the_screen(module, args, body, expected):
    result = _run(module, args, body)
    assert result.exit_code == 0, (result.output, result.exception)
    for text in expected:
        assert text in result.output


def test_bulk_delete_says_how_many_leads_before_it_asks():
    impact = {"data": {"leadCount": 42, "leadsInCampaigns": 7, "campaigns": [{"name": "Q1", "status": "active", "leads": 7}]}}
    result = _run("leads", ["leads", "bulk-delete", "--filter-search", "acme"], impact, input="n\n")
    assert "42 leads selected, 7 still running in campaigns" in result.output
    assert result.output.index("42 leads") < result.output.index("Delete these leads?")
    assert result.exit_code == 1
