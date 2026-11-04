from __future__ import annotations

import sys
from dataclasses import asdict
from typing import Optional

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_detail, print_error, print_json, print_meta, print_table


@click.group()
def jobs() -> None:
    """Read background jobs (lead imports, verification runs)."""


@jobs.command("list")
@click.option("--page", default=1, type=int)
@click.option("--limit", default=25, type=int)
@click.option("--type", "job_type", default=None, help="Job type, for example lead_import or email_verification")
@click.option("--status", default=None, help="pending, running, completed or failed")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def jobs_list(page: int, limit: int, job_type: Optional[str], status: Optional[str], as_json: bool) -> None:
    """List background jobs, newest first."""
    client = get_client()
    try:
        result = client.jobs.list(page=page, page_size=limit, type=job_type, status=status)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json({"data": [asdict(j) for j in result.data], "meta": asdict(result.meta)})
        return

    if not result.data:
        click.echo("No jobs found.")
        return

    print_table(
        result.data,
        ["ID", "Type", "Status", "Progress", "Created"],
        {
            "ID": "id", "Type": "type", "Status": "status",
            "Progress": lambda j: f"{j.completed_items}/{j.total_items}",
            "Created": "created_at",
        },
    )
    print_meta(result.meta)


@jobs.command("get")
@click.argument("job_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def jobs_get(job_id: str, as_json: bool) -> None:
    """Show one job."""
    client = get_client()
    try:
        job = client.jobs.get(job_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(job)
        return

    print_detail(job, [
        "id", "type", "status", "progress", "total_items", "completed_items",
        "result", "error", "started_at", "completed_at", "created_at",
    ])
