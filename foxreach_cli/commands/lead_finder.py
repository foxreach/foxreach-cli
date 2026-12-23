from __future__ import annotations

import re
import sys
from typing import Optional

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_error, print_json, print_table


@click.group("lead-finder")
def lead_finder() -> None:
    """Lead Finder: search, reveal, and manage prospect lists."""


@lead_finder.command("credits")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lf_credits(as_json: bool) -> None:
    """Show Lead Finder credit balance and search budget."""
    client = get_client()
    try:
        c = client.lead_finder.credits()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json({
            "balance": c.balance,
            "expiresAt": c.expires_at,
            "monthlyIncluded": c.monthly_included,
            "searchPagesUsedToday": c.search_pages_used_today,
            "searchPagesAllowedToday": c.search_pages_allowed_today,
        })
        return

    click.echo(f"  Balance:              {c.balance}")
    click.echo(f"  Monthly included:     {c.monthly_included}")
    click.echo(f"  Expires at:           {c.expires_at or '—'}")
    click.echo(f"  Search pages today:   {c.search_pages_used_today} / {c.search_pages_allowed_today}")


@lead_finder.command("search")
@click.option("--filters", default="{}", help="JSON filter object")
@click.option("--page-size", default=25, type=int, help="Results per page")
@click.option("--page-token", default=None, help="Pagination token for next page")
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def lf_search(filters: str, page_size: int, page_token: Optional[str], as_json: bool) -> None:
    """Search people by filters. Consumes one search page."""
    import json as _json
    client = get_client()
    try:
        parsed = _json.loads(filters)
        result = client.lead_finder.search(parsed, page_size=page_size, page_token=page_token)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    except _json.JSONDecodeError as e:
        print_error(f"Invalid JSON in --filters: {e}")
        sys.exit(1)
    print_json(result)


# The fields POST /lead-finder/reveal reads from each person (RevealPerson in
# backend/app/routers/lead_finder.py). Search rows carry more (headline, reveal
# status); those are dropped. The SDK camel-cases the keys on the way out.
_REVEAL_FIELDS = (
    "id", "first_name", "last_name", "title", "company", "company_domain",
    "linkedin_url", "location", "industry", "company_size",
)


def _snake(key: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", key).lower()


def _load_people(source: str) -> list:
    """Person rows from `lead-finder search` output (or a JSON list of rows)."""
    import json as _json
    text = sys.stdin.read() if source == "-" else open(source, encoding="utf-8").read()
    data = _json.loads(text)
    rows = data.get("people") if isinstance(data, dict) else data
    if not isinstance(rows, list):
        raise ValueError("expected the output of `foxreach lead-finder search` or a JSON list of people")
    people = []
    for row in rows:
        if not isinstance(row, dict) or not row.get("id"):
            raise ValueError("every person needs an id")
        snaked = {_snake(k): v for k, v in row.items()}
        people.append({k: snaked[k] for k in _REVEAL_FIELDS if snaked.get(k) is not None})
    return people


@lead_finder.command("reveal")
@click.option("--from-file", "source", default=None,
              help="JSON from `foxreach lead-finder search` (or a list of person rows); - reads stdin")
@click.option("--person-ids", multiple=True, help="Only reveal these ids from the file (repeat or comma-separate)")
@click.option("--campaign", "campaign_id", default=None, help="Add revealed leads to this campaign")
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def lf_reveal(source: Optional[str], person_ids, campaign_id: Optional[str], as_json: bool) -> None:
    """Reveal work emails for people from a search result. Spends reveal credits. Requires write scope.

    The API finds an email by name plus company or domain, so it needs the
    person rows from a search, not ids alone:

      foxreach lead-finder search --filters '{...}' > people.json
      foxreach lead-finder reveal --from-file people.json --person-ids ID1,ID2
    """
    if not source:
        print_error(
            "Pass --from-file with the output of `foxreach lead-finder search`: "
            "the API needs each person's name and company, an id alone reveals nothing"
        )
        sys.exit(1)
    try:
        people = _load_people(source)
    except (OSError, ValueError) as e:
        print_error(f"Could not read people from {source}: {e}")
        sys.exit(1)
    wanted = [i.strip() for v in person_ids for i in v.split(",") if i.strip()]
    if wanted:
        by_id = {p["id"]: p for p in people}
        missing = [i for i in wanted if i not in by_id]
        if missing:
            print_error(f"Not in {source}: {', '.join(missing)}")
            sys.exit(1)
        people = [by_id[i] for i in wanted]
    if not people:
        print_error("No people to reveal")
        sys.exit(1)
    if len(people) > 100:
        print_error(f"At most 100 people per reveal, got {len(people)}; narrow it with --person-ids")
        sys.exit(1)
    client = get_client()
    try:
        result = client.lead_finder.reveal(people, campaign_id=campaign_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@lead_finder.command("reveals")
@click.option("--month", default=None, help="YYYY-MM to scope history")
@click.option("--status", default=None, help="Filter by status")
@click.option("--q", default=None, help="Search query")
@click.option("--page", default=1, type=int)
@click.option("--limit", default=50, type=int)
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def lf_reveals(month, status, q, page: int, limit: int, as_json: bool) -> None:
    """Show reveal history."""
    client = get_client()
    try:
        result = client.lead_finder.list_reveals(
            month=month, status=status, q=q, page=page, page_size=limit
        )
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@lead_finder.command("lists")
@click.option("--kind", default=None, help="Filter by list kind (people/company)")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lf_lists(kind: Optional[str], as_json: bool) -> None:
    """Show Lead Finder lists."""
    client = get_client()
    try:
        items = client.lead_finder.list_lead_finder_lists(kind=kind)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json([{"id": i.id, "name": i.name, "kind": i.kind, "itemCount": i.item_count} for i in items])
        return

    if not items:
        click.echo("No lists found.")
        return

    print_table(items, ["ID", "Name", "Kind", "Count"], {
        "ID": "id", "Name": "name", "Kind": "kind", "Count": "item_count",
    })


@lead_finder.command("saved-searches")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lf_saved_searches(as_json: bool) -> None:
    """Show Lead Finder saved searches."""
    client = get_client()
    try:
        items = client.lead_finder.list_saved_searches()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        # last_count is the SDK's older name for last_total; SDK 0.6.0 has only that.
        print_json([{"id": i.id, "name": i.name, "lastTotal": i.last_count, "lastCount": i.last_count} for i in items])
        return

    if not items:
        click.echo("No saved searches found.")
        return

    print_table(items, ["ID", "Name", "Last Count"], {
        "ID": "id", "Name": "name", "Last Count": "last_count",
    })


@lead_finder.command("filter-options")
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def lf_filter_options(as_json: bool) -> None:
    """Show available filter options (industries, countries, keys)."""
    client = get_client()
    try:
        result = client.lead_finder.filter_options()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@lead_finder.command("count")
@click.option("--filters", default="{}", help="JSON filter object")
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def lf_count(filters: str, as_json: bool) -> None:
    """Count people matching filters without using a search page."""
    import json as _json
    client = get_client()
    try:
        parsed = _json.loads(filters)
        result = client.lead_finder.count(parsed)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    except _json.JSONDecodeError as e:
        print_error(f"Invalid JSON in --filters: {e}")
        sys.exit(1)
    print_json(result)


@lead_finder.command("companies-count")
@click.option("--filters", default="{}", help="JSON filter object")
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def lf_companies_count(filters: str, as_json: bool) -> None:
    """Count companies matching filters."""
    import json as _json
    client = get_client()
    try:
        parsed = _json.loads(filters)
        result = client.lead_finder.count_companies(parsed)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    except _json.JSONDecodeError as e:
        print_error(f"Invalid JSON in --filters: {e}")
        sys.exit(1)
    print_json(result)


@lead_finder.command("companies-search")
@click.option("--filters", default="{}", help="JSON filter object")
@click.option("--page-size", default=25, type=int, help="Results per page")
@click.option("--page-token", default=None, help="Pagination token for next page")
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def lf_companies_search(filters: str, page_size: int, page_token: Optional[str], as_json: bool) -> None:
    """Search companies by filters."""
    import json as _json
    client = get_client()
    try:
        parsed = _json.loads(filters)
        result = client.lead_finder.search_companies(parsed, page_size=page_size, page_token=page_token)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    except _json.JSONDecodeError as e:
        print_error(f"Invalid JSON in --filters: {e}")
        sys.exit(1)
    print_json(result)


@lead_finder.command("add-to-leads")
@click.option("--reveal-ids", required=True, help="Comma-separated reveal IDs")
@click.option("--campaign", "campaign_id", default=None, help="Add leads directly to this campaign")
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def lf_add_to_leads(reveal_ids: str, campaign_id: Optional[str], as_json: bool) -> None:
    """Add revealed contacts to your leads workspace. Requires write scope."""
    ids = [i.strip() for i in reveal_ids.split(",") if i.strip()]
    client = get_client()
    try:
        result = client.lead_finder.add_to_leads(reveal_ids=ids, campaign_id=campaign_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@lead_finder.command("reveals-get")
@click.argument("batch_id")
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def lf_reveals_get(batch_id: str, as_json: bool) -> None:
    """Get a single reveal batch by ID."""
    client = get_client()
    try:
        result = client.lead_finder.get_reveal_batch(batch_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@lead_finder.command("create-list")
@click.argument("name")
@click.argument("kind")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lead_finder_create_list(name, kind, as_json: bool) -> None:
    """Create an empty people or companies list. Requires write scope."""
    client = get_client()
    try:
        result = client.lead_finder.create_list(name, kind)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@lead_finder.command("get-list")
@click.argument("list_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lead_finder_get_list(list_id, as_json: bool) -> None:
    """Read one list with its item count. Requires read scope."""
    client = get_client()
    try:
        result = client.lead_finder.get_list(list_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@lead_finder.command("rename-list")
@click.argument("list_id")
@click.argument("name")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lead_finder_rename_list(list_id, name, as_json: bool) -> None:
    """Rename a list. Requires write scope."""
    client = get_client()
    try:
        result = client.lead_finder.rename_list(list_id, name)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@lead_finder.command("delete-list")
@click.argument("list_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lead_finder_delete_list(list_id, as_json: bool) -> None:
    """Delete a list and its items. Reveals and leads already created stay. Requires write scope."""
    client = get_client()
    try:
        result = client.lead_finder.delete_list(list_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@lead_finder.command("list-items")
@click.argument("list_id")
@click.option("--page", "page", default=None)
@click.option("--page-size", "page_size", default=None)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lead_finder_list_items(list_id, page, page_size, as_json: bool) -> None:
    """One page of a list's items with reveal status and lead link (page size 1 to 100). Requires read scope."""
    client = get_client()
    try:
        result = client.lead_finder.list_items(list_id, page=page, page_size=page_size)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@lead_finder.command("add-items")
@click.argument("list_id")
@click.argument("items")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lead_finder_add_items(list_id, items, as_json: bool) -> None:
    """Save up to 200 people or companies, each {key, snapshot}. Requires write scope."""
    client = get_client()
    try:
        result = client.lead_finder.add_items(list_id, items)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@lead_finder.command("remove-items")
@click.argument("list_id")
@click.argument("keys")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lead_finder_remove_items(list_id, keys, as_json: bool) -> None:
    """Remove up to 5,000 items by key. Requires write scope."""
    client = get_client()
    try:
        result = client.lead_finder.remove_items(list_id, keys)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@lead_finder.command("reveal-list")
@click.argument("list_id")
@click.argument("keys")
@click.option("--campaign-id", "campaign_id", default=None)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lead_finder_reveal_list(list_id, keys, campaign_id, as_json: bool) -> None:
    """Reveal work emails for up to 100 people in a list. SPENDS REVEAL CREDITS, one per newly looked-up person. Requires write scope."""
    client = get_client()
    try:
        result = client.lead_finder.reveal_list(list_id, keys, campaign_id=campaign_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@lead_finder.command("add-list-to-leads")
@click.argument("list_id")
@click.option("--keys", "keys", default=None)
@click.option("--campaign-id", "campaign_id", default=None)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lead_finder_add_list_to_leads(list_id, keys, campaign_id, as_json: bool) -> None:
    """Add the revealed people of a list to Leads. Free; counts toward the contact limit. Requires write scope."""
    client = get_client()
    try:
        result = client.lead_finder.add_list_to_leads(list_id, keys=keys, campaign_id=campaign_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@lead_finder.command("export-list")
@click.argument("list_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lead_finder_export_list(list_id, as_json: bool) -> None:
    """Download a list as CSV text (at most 5,000 rows). Requires read scope."""
    client = get_client()
    try:
        result = client.lead_finder.export_list(list_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    click.echo(result)


@lead_finder.command("create-saved-search")
@click.argument("name")
@click.argument("kind")
@click.option("--filters", "filters", default=None)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lead_finder_create_saved_search(name, kind, filters, as_json: bool) -> None:
    """Store a set of filters to re-run later. Requires write scope."""
    client = get_client()
    try:
        result = client.lead_finder.create_saved_search(name, kind, filters=filters)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@lead_finder.command("get-saved-search")
@click.argument("saved_search_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lead_finder_get_saved_search(saved_search_id, as_json: bool) -> None:
    """Read one saved search. Requires read scope."""
    client = get_client()
    try:
        result = client.lead_finder.get_saved_search(saved_search_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@lead_finder.command("update-saved-search")
@click.argument("saved_search_id")
@click.option("--name", "name", default=None)
@click.option("--alert-enabled", "alert_enabled", default=None)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lead_finder_update_saved_search(saved_search_id, name, alert_enabled, as_json: bool) -> None:
    """Rename a saved search or switch its alert. Requires write scope."""
    client = get_client()
    try:
        result = client.lead_finder.update_saved_search(saved_search_id, name=name, alert_enabled=alert_enabled)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@lead_finder.command("delete-saved-search")
@click.argument("saved_search_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lead_finder_delete_saved_search(saved_search_id, as_json: bool) -> None:
    """Delete a saved search. Requires write scope."""
    client = get_client()
    try:
        result = client.lead_finder.delete_saved_search(saved_search_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@lead_finder.command("run-saved-search")
@click.argument("saved_search_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lead_finder_run_saved_search(saved_search_id, as_json: bool) -> None:
    """Count the current matches of a saved search. Free: no reveal credits or search budget. Requires write scope."""
    client = get_client()
    try:
        result = client.lead_finder.run_saved_search(saved_search_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)
