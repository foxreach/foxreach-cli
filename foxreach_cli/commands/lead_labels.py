from __future__ import annotations

import sys
from dataclasses import asdict
from typing import Optional

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_detail, print_error, print_json, print_success, print_table

COLORS = ["neutral", "brand", "success", "warning", "error", "info"]
MEANINGS = ["positive", "neutral", "negative"]


@click.group("lead-labels")
def lead_labels() -> None:
    """Manage lead labels."""


@lead_labels.command("list")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def labels_list(as_json: bool) -> None:
    """List the workspace's lead labels."""
    client = get_client()
    try:
        labels = client.lead_labels.list()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json([asdict(l) for l in labels])
        return
    if not labels:
        click.echo("No lead labels.")
        return
    print_table(
        labels,
        ["ID", "Name", "Color", "Meaning"],
        {"ID": "id", "Name": "name", "Color": "color", "Meaning": "meaning"},
    )


@lead_labels.command("get")
@click.argument("label_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def labels_get(label_id: str, as_json: bool) -> None:
    """Show one lead label."""
    client = get_client()
    try:
        label = client.lead_labels.get(label_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(asdict(label))
        return
    print_detail(label, ["id", "name", "color", "meaning"])


@lead_labels.command("create")
@click.argument("name")
@click.option("--color", default=None, type=click.Choice(COLORS))
@click.option("--meaning", default=None, type=click.Choice(MEANINGS))
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def labels_create(name: str, color: Optional[str], meaning: Optional[str], as_json: bool) -> None:
    """Create a lead label. Requires write scope."""
    client = get_client()
    try:
        label = client.lead_labels.create(name, color=color, meaning=meaning)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(asdict(label))
        return
    print_success(f"Label created: {label.name} (ID: {label.id})")


@lead_labels.command("update")
@click.argument("label_id")
@click.option("--name", default=None)
@click.option("--color", default=None, type=click.Choice(COLORS))
@click.option("--meaning", default=None, type=click.Choice(MEANINGS))
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def labels_update(label_id: str, name: Optional[str], color: Optional[str], meaning: Optional[str], as_json: bool) -> None:
    """Rename or recolor a lead label. Requires write scope."""
    client = get_client()
    try:
        label = client.lead_labels.update(label_id, name=name, color=color, meaning=meaning)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(asdict(label))
        return
    print_success(f"Label updated: {label.name}")


@lead_labels.command("delete")
@click.argument("label_id")
def labels_delete(label_id: str) -> None:
    """Delete a lead label and remove it from every lead. Requires write scope."""
    client = get_client()
    try:
        client.lead_labels.delete(label_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success("Label deleted.")


@lead_labels.command("assign")
@click.argument("lead_id")
@click.argument("label_id")
def labels_assign(lead_id: str, label_id: str) -> None:
    """Put a label on a lead. Requires write scope."""
    client = get_client()
    try:
        client.lead_labels.assign(lead_id, label_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success("Label assigned.")


@lead_labels.command("unassign")
@click.argument("lead_id")
@click.argument("label_id")
def labels_unassign(lead_id: str, label_id: str) -> None:
    """Take a label off a lead. Requires write scope."""
    client = get_client()
    try:
        client.lead_labels.unassign(lead_id, label_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success("Label removed.")


@lead_labels.command("test")
@click.option("--body", required=True, help="The reply text to categorize")
@click.option("--subject", default=None)
@click.option("--from-email", default=None)
def labels_test(body: str, subject: Optional[str], from_email: Optional[str]) -> None:
    """Run the reply categorizer on pasted text. Costs 1 AI credit. The result is a built-in category, not a custom label."""
    client = get_client()
    try:
        result = client.lead_labels.test(body, subject=subject, from_email=from_email)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)
