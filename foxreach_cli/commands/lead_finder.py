from __future__ import annotations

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


@lead_finder.command("reveal")
@click.option("--person-ids", multiple=True, help="Provider person IDs to reveal")
@click.option("--campaign", "campaign_id", default=None, help="Add revealed leads to this campaign")
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def lf_reveal(person_ids, campaign_id: Optional[str], as_json: bool) -> None:
    """Reveal work emails for given person IDs. Spends reveal credits. Requires write scope."""
    if not person_ids:
        print_error("Provide at least one --person-ids value")
        sys.exit(1)
    client = get_client()
    people = [{"id": pid} for pid in person_ids]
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
        print_json([{"id": i.id, "name": i.name, "lastCount": i.last_count} for i in items])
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
