from __future__ import annotations

import sys
from dataclasses import asdict
from typing import Optional

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import console, print_error, print_json, print_success, print_table

INTEREST_STATUSES = ["interested", "not_interested", "out_of_office"]
TASK_STATUSES = ["open", "completed", "overdue"]


def _money(value: Optional[float]) -> str:
    return f"{value:,.2f}" if value is not None else ""


def _by_currency(totals) -> str:
    """Per-currency totals, for example "4,800.00 USD, 12,000.00 EUR"."""
    return ", ".join(f"{_money(v)} {code}" for code, v in sorted((totals or {}).items())) or "0.00"


def _lead_name(lead) -> str:
    name = " ".join(p for p in (lead.first_name, lead.last_name) if p)
    return name or lead.email


@click.group("crm")
def crm() -> None:
    """CRM pipeline: stages, the pipeline board and follow-up tasks."""


@crm.group("stages")
def stages() -> None:
    """Pipeline stages."""


@stages.command("list")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def stages_list(as_json: bool) -> None:
    """List the pipeline stages in board order."""
    client = get_client()
    try:
        rows = client.crm.stages.list()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json([asdict(s) for s in rows])
        return
    if not rows:
        click.echo("No pipeline stages.")
        return
    print_table(
        rows,
        ["ID", "Name", "Kind", "Leads", "Value"],
        {"ID": "id", "Name": "name", "Kind": "kind", "Leads": "lead_count", "Value": lambda s: _by_currency(s.value_by_currency)},
    )


@crm.command("pipeline")
@click.option("--search", default=None, help="Search by email, name or company")
@click.option("--owner", "owner_user_id", default=None, help="Only leads owned by this workspace member (user id)")
@click.option("--interest-status", default=None, type=click.Choice(INTEREST_STATUSES))
@click.option("--limit-per-stage", default=None, type=int, help="Leads shown per stage")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def pipeline(search: Optional[str], owner_user_id: Optional[str], interest_status: Optional[str], limit_per_stage: Optional[int], as_json: bool) -> None:
    """Show the pipeline board: each stage with its leads, plus totals."""
    client = get_client()
    try:
        board = client.crm.pipeline(
            search=search, owner_user_id=owner_user_id, interest_status=interest_status, limit_per_stage=limit_per_stage,
        )
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(asdict(board))
        return
    s = board.summary
    console.print(
        f"Open: {s.open_count} ({_by_currency(s.open_value_by_currency)})  "
        f"Won: {s.won_count} ({_by_currency(s.won_value_by_currency)})  "
        f"Lost: {s.lost_count} ({_by_currency(s.lost_value_by_currency)})  "
        f"Unstaged leads: {s.unstaged_count}  Open tasks: {s.open_tasks_count}"
    )
    for stage in board.stages:
        console.print(f"\n[bold]{stage.name}[/bold]  [dim]{stage.kind}, {stage.lead_count} leads, {_by_currency(stage.value_by_currency)}[/dim]")
        if not stage.leads:
            click.echo("  No leads.")
            continue
        print_table(
            stage.leads,
            ["ID", "Lead", "Company", "Deal"],
            {
                "ID": "id",
                "Lead": _lead_name,
                "Company": "company",
                "Deal": lambda l: f"{_money(l.deal_value)} {l.deal_currency or ''}".strip(),
            },
        )


@crm.group("tasks")
def tasks() -> None:
    """Follow-up tasks."""


@tasks.command("list")
@click.option("--lead-id", default=None, help="Only tasks on this lead")
@click.option("--status", default=None, type=click.Choice(TASK_STATUSES))
@click.option("--assignee", "assigned_user_id", default=None, help="Only tasks assigned to this workspace member (user id)")
@click.option("--limit", default=None, type=click.IntRange(1, 200), help="Tasks per page, 1 to 200 (100 by default)")
@click.option("--page", default=None, type=click.IntRange(min=1), help="Page number")
@click.option("--all", "fetch_all", is_flag=True, help="Fetch every matching task (--page is ignored)")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def tasks_list(lead_id: Optional[str], status: Optional[str], assigned_user_id: Optional[str], limit: Optional[int], page: Optional[int], fetch_all: bool, as_json: bool) -> None:
    """List follow-up tasks."""
    client = get_client()
    try:
        result = client.crm.tasks.list_page(
            lead_id=lead_id, status=status, assigned_user_id=assigned_user_id, limit=limit, page=None if fetch_all else page,
        )
        rows = list(result.auto_paging_iter()) if fetch_all else result.data
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json([asdict(t) for t in rows])
        return
    if not rows:
        click.echo("No tasks.")
        return
    print_table(
        rows,
        ["ID", "Title", "Lead", "Due", "Done"],
        {
            "ID": "id",
            "Title": "title",
            "Lead": lambda t: (t.lead or {}).get("email") or t.lead_id,
            "Due": "due_at",
            "Done": lambda t: "yes" if t.completed else "no",
        },
    )
    if result.meta.total > len(rows):
        click.echo(f"\nPage {result.meta.page} of {result.meta.total_pages}, {result.meta.total} tasks in all. Use --page or --all for the rest.")


@tasks.command("create")
@click.option("--lead-id", required=True, help="The lead the task is about")
@click.option("--title", required=True, help="What to do")
@click.option("--due", "due_at", default=None, help="Due date-time, ISO 8601 (for example 2026-12-15T09:00:00Z)")
@click.option("--assignee", "assigned_user_id", default=None, help="Workspace member (user id) to assign it to")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def tasks_create(lead_id: str, title: str, due_at: Optional[str], assigned_user_id: Optional[str], as_json: bool) -> None:
    """Create a follow-up task on a lead. Requires write scope."""
    client = get_client()
    try:
        task = client.crm.tasks.create(lead_id, title, due_at=due_at, assigned_user_id=assigned_user_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(asdict(task))
        return
    print_success(f"Task created: {task.title} (ID: {task.id})")


@tasks.command("complete")
@click.argument("task_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def tasks_complete(task_id: str, as_json: bool) -> None:
    """Mark a follow-up task done. Requires write scope."""
    client = get_client()
    try:
        task = client.crm.tasks.complete(task_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(asdict(task))
        return
    print_success(f"Task completed: {task.title}")
