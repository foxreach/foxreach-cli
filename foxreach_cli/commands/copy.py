from __future__ import annotations

import sys
from typing import Optional

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_error, print_json


def _read_text(value: Optional[str], file_path: Optional[str]) -> str:
    if file_path:
        with open(file_path, encoding="utf-8") as fh:
            return fh.read()
    return value or ""


@click.group()
def copy() -> None:
    """Check and rewrite email copy."""


@copy.command("judge")
@click.option("--subject", default="", help="Subject line")
@click.option("--body", default=None, help="Body text")
@click.option("--body-file", type=click.Path(exists=True, dir_okay=False), default=None, help="Read the body from a file")
@click.option("--html", "send_as_html", is_flag=True, help="Body is HTML")
@click.option("--step", "step_number", default=1, type=int, show_default=True, help="Sequence step")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def copy_judge(subject: str, body: Optional[str], body_file: Optional[str], send_as_html: bool, step_number: int, as_json: bool) -> None:
    """Score a draft for inbox placement. Free."""
    client = get_client()
    try:
        result = client.copy.judge(subject, _read_text(body, body_file), send_as_html=send_as_html, step_number=step_number)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(result)
        return
    verdict = result.get("verdict", {})
    click.echo(f"  Score:      {verdict.get('score')}/100")
    click.echo(f"  Placement:  {verdict.get('placement')}")
    click.echo(f"  Summary:    {verdict.get('summary')}")
    click.echo(f"  Flags:      {len(verdict.get('flags', []))}")


@copy.command("rewrite")
@click.option("--subject", default="", help="Subject line")
@click.option("--body", default=None, help="Body text")
@click.option("--body-file", type=click.Path(exists=True, dir_okay=False), default=None, help="Read the body from a file")
@click.option("--html", "send_as_html", is_flag=True, help="Body is HTML")
@click.option("--step", "step_number", default=1, type=int, show_default=True, help="Sequence step")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def copy_rewrite(subject: str, body: Optional[str], body_file: Optional[str], send_as_html: bool, step_number: int, as_json: bool) -> None:
    """Rewrite the whole draft. Costs 1 AI credit."""
    client = get_client()
    try:
        result = client.copy.rewrite(subject, _read_text(body, body_file), send_as_html=send_as_html, step_number=step_number)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(result)
        return
    click.echo(f"  Subject:  {result.get('subject')}")
    click.echo("")
    click.echo(result.get("body_text", ""))
