"""`lead-finder reveal` must post rows the API can search.

`POST /lead-finder/reveal` looks each person up by name plus company or domain
(`PersonSnapshot.lookup_row`, backend/app/services/lead_finder/service.py).
A row with only an id comes back `unsearchable` and nothing is revealed, so
the CLI has to send the person rows from a search result, not bare ids.
These tests run a real ``FoxReach`` client against respx and assert on the
JSON body the API would receive.
"""

import json
import os
import sys
from unittest.mock import patch

import httpx
import respx
from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach import FoxReach  # noqa: E402

from foxreach_cli.main import cli  # noqa: E402

BASE = "https://api.test.io/api/v1"
REVEAL_OK = {"data": {"batchId": "b1", "requested": 1, "charged": 1, "reused": 0,
                      "inProgress": 0, "unsearchable": 0, "balance": 9, "addedToCampaign": 0}}

# What `foxreach lead-finder search` prints: the SDK snake-cases the response.
SEARCH_OUTPUT = {
    "total": 2,
    "next_page_token": None,
    "people": [
        {"id": "p1", "first_name": "Jane", "last_name": "Doe", "title": "CEO",
         "company": "Acme", "company_domain": "acme.test", "linkedin_url": None,
         "location": "Berlin", "industry": "Software", "company_size": 40,
         "headline": "Building Acme", "reveal_status": None, "revealed_email": None, "in_leads": False},
        {"id": "p2", "first_name": "Sam", "last_name": "Lee", "title": "CTO",
         "company": "Beta", "company_domain": None, "linkedin_url": None,
         "location": None, "industry": None, "company_size": None,
         "headline": None, "reveal_status": None, "revealed_email": None, "in_leads": False},
    ],
}


def _searchable(person: dict) -> bool:
    """Same rule as PersonSnapshot.lookup_row on the server."""
    has_name = person.get("firstName") or person.get("lastName")
    has_target = person.get("companyDomain") or person.get("company")
    return bool(has_name and has_target)


def _run(args, input=None):
    client = FoxReach(api_key="otr_test", base_url=BASE, max_retries=0)
    with patch("foxreach_cli.commands.lead_finder.get_client", return_value=client):
        return CliRunner().invoke(cli, args, input=input)


@respx.mock
def test_reveal_never_posts_id_only_rows():
    route = respx.post(f"{BASE}/lead-finder/reveal").mock(return_value=httpx.Response(200, json=REVEAL_OK))
    result = _run(["lead-finder", "reveal", "--person-ids", "p1"])
    for call in route.calls:
        people = json.loads(call.request.content)["people"]
        assert all(_searchable(p) for p in people), f"posted unsearchable rows: {people}"
    assert result.exit_code != 0
    assert "--from-file" in result.output


@respx.mock
def test_reveal_from_search_file_posts_full_rows(tmp_path):
    path = tmp_path / "search.json"
    path.write_text(json.dumps(SEARCH_OUTPUT))
    route = respx.post(f"{BASE}/lead-finder/reveal").mock(return_value=httpx.Response(200, json=REVEAL_OK))
    result = _run(["lead-finder", "reveal", "--from-file", str(path), "--campaign", "cmp_1"])
    assert result.exit_code == 0, result.output
    body = json.loads(route.calls.last.request.content)
    assert body["campaignId"] == "cmp_1"
    assert [p["id"] for p in body["people"]] == ["p1", "p2"]
    assert all(_searchable(p) for p in body["people"])
    assert body["people"][0] == {
        "id": "p1", "firstName": "Jane", "lastName": "Doe", "title": "CEO", "company": "Acme",
        "companyDomain": "acme.test", "location": "Berlin", "industry": "Software", "companySize": 40,
    }


@respx.mock
def test_reveal_person_ids_pick_rows_from_the_file(tmp_path):
    path = tmp_path / "search.json"
    path.write_text(json.dumps(SEARCH_OUTPUT["people"]))  # a bare list of rows also works
    route = respx.post(f"{BASE}/lead-finder/reveal").mock(return_value=httpx.Response(200, json=REVEAL_OK))
    result = _run(["lead-finder", "reveal", "--from-file", str(path), "--person-ids", "p2"])
    assert result.exit_code == 0, result.output
    people = json.loads(route.calls.last.request.content)["people"]
    assert [p["id"] for p in people] == ["p2"]
    assert people[0]["firstName"] == "Sam" and people[0]["company"] == "Beta"


@respx.mock
def test_reveal_reads_stdin_and_rejects_unknown_ids():
    route = respx.post(f"{BASE}/lead-finder/reveal").mock(return_value=httpx.Response(200, json=REVEAL_OK))
    result = _run(["lead-finder", "reveal", "--from-file", "-", "--person-ids", "p1,p9"],
                  input=json.dumps(SEARCH_OUTPUT))
    assert result.exit_code != 0
    assert "p9" in result.output
    assert not route.called
