from __future__ import annotations

import sys
from dataclasses import asdict
from typing import Optional

import click

from foxreach import FoxReachError, SequenceCreate, SequenceUpdate, VariantCreate, VariantUpdate

from ..client_factory import get_client
from ..output import print_detail, print_error, print_json, print_success, print_table


@click.group()
def sequences() -> None:
    """Manage campaign sequences (email steps)."""


@sequences.command("list")
@click.option("--campaign", required=True, help="Campaign ID")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def sequences_list(campaign: str, as_json: bool) -> None:
    """List sequences for a campaign."""
    client = get_client()
    try:
        items = client.campaigns.sequences.list(campaign)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json([asdict(s) for s in items])
        return

    if not items:
        click.echo("No sequences found.")
        return

    print_table(
        items,
        ["ID", "Step", "Name", "Subject", "Delay Days"],
        {"ID": "id", "Step": "step_number", "Name": "name", "Subject": "subject", "Delay Days": "delay_days"},
    )


@sequences.command("create")
@click.option("--campaign", required=True, help="Campaign ID")
@click.option("--body", required=True, help="Email body (supports {{variables}})")
@click.option("--subject", required=True, help="Email subject")
@click.option("--name", default=None, help="Step name")
@click.option("--delay-days", default=1, type=int, help="Days to wait before sending")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def sequences_create(
    campaign: str,
    body: str,
    subject: str,
    name: Optional[str],
    delay_days: int,
    as_json: bool,
) -> None:
    """Add a sequence step to a campaign. The server assigns the step number."""
    client = get_client()
    try:
        seq = client.campaigns.sequences.create(campaign, SequenceCreate(
            body=body,
            subject=subject,
            name=name,
            delay_days=delay_days,
        ))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(seq)
    else:
        print_success(f"Sequence created: {seq.id} (step {seq.step_number})")


@sequences.command("update")
@click.option("--campaign", required=True, help="Campaign ID")
@click.option("--sequence", "sequence_id", required=True, help="Sequence ID")
@click.option("--body", default=None, help="Email body")
@click.option("--subject", default=None, help="Email subject")
@click.option("--delay-days", default=None, type=int, help="Days to wait before sending")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def sequences_update(
    campaign: str,
    sequence_id: str,
    body: Optional[str],
    subject: Optional[str],
    delay_days: Optional[int],
    as_json: bool,
) -> None:
    """Update a sequence step."""
    client = get_client()
    try:
        seq = client.campaigns.sequences.update(campaign, sequence_id, SequenceUpdate(
            body=body,
            subject=subject,
            delay_days=delay_days,
        ))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(seq)
    else:
        print_success(f"Sequence updated: {seq.id}")


@sequences.command("delete")
@click.option("--campaign", required=True, help="Campaign ID")
@click.option("--sequence", "sequence_id", required=True, help="Sequence ID")
@click.confirmation_option(prompt="Are you sure you want to delete this sequence?")
def sequences_delete(campaign: str, sequence_id: str) -> None:
    """Delete a sequence step."""
    client = get_client()
    try:
        client.campaigns.sequences.delete(campaign, sequence_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success(f"Sequence deleted: {sequence_id}")


@sequences.group("variants")
def variants() -> None:
    """A/B variants of a sequence step."""


@variants.command("list")
@click.option("--campaign", required=True, help="Campaign ID")
@click.option("--step", "sequence_id", required=True, help="Sequence step ID")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def variants_list(campaign: str, sequence_id: str, as_json: bool) -> None:
    """List the variants of a step."""
    client = get_client()
    try:
        items = client.campaigns.sequences.list_variants(campaign, sequence_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json([asdict(v) for v in items])
        return
    if not items:
        click.echo("No variants.")
        return
    print_table(items, ["ID", "Label", "Weight", "Subject"],
                {"ID": "id", "Label": "label", "Weight": "weight", "Subject": "subject"})


@variants.command("add")
@click.option("--campaign", required=True, help="Campaign ID")
@click.option("--step", "sequence_id", required=True, help="Sequence step ID")
@click.option("--label", default="A", help="Unique label within the step, e.g. A or B")
@click.option("--subject", required=True, help="Variant subject")
@click.option("--body", required=True, help="Variant body")
@click.option("--weight", default=1, type=int, help="Share of sends relative to the other variants")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def variants_add(campaign: str, sequence_id: str, label: str, subject: str, body: str, weight: int, as_json: bool) -> None:
    """Add a variant. The campaign must not be active."""
    client = get_client()
    try:
        v = client.campaigns.sequences.create_variant(campaign, sequence_id, VariantCreate(subject=subject, body=body, label=label, weight=weight))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(v)
    else:
        print_success(f"Variant {v.label} created: {v.id}")


@variants.command("update")
@click.argument("variant_id")
@click.option("--campaign", required=True, help="Campaign ID")
@click.option("--step", "sequence_id", required=True, help="Sequence step ID")
@click.option("--label", default=None)
@click.option("--subject", default=None)
@click.option("--body", default=None)
@click.option("--weight", default=None, type=int)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def variants_update(variant_id: str, campaign: str, sequence_id: str, label, subject, body, weight, as_json: bool) -> None:
    """Update a variant."""
    client = get_client()
    try:
        v = client.campaigns.sequences.update_variant(
            campaign, sequence_id, variant_id, VariantUpdate(label=label, subject=subject, body=body, weight=weight))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(v)
    else:
        print_success(f"Variant {v.label} updated")


@variants.command("delete")
@click.argument("variant_id")
@click.option("--campaign", required=True, help="Campaign ID")
@click.option("--step", "sequence_id", required=True, help="Sequence step ID")
@click.option("--yes", is_flag=True, help="Skip the confirmation prompt")
def variants_delete(variant_id: str, campaign: str, sequence_id: str, yes: bool) -> None:
    """Delete a variant. With two variants on the step, the other is deleted too."""
    if not yes:
        click.confirm("Delete this variant (the step's other variant goes with it when there are two)?", abort=True)
    client = get_client()
    try:
        client.campaigns.sequences.delete_variant(campaign, sequence_id, variant_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success("Variant deleted")


@variants.command("stats")
@click.option("--campaign", required=True, help="Campaign ID")
@click.option("--step", "sequence_id", required=True, help="Sequence step ID")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def variants_stats(campaign: str, sequence_id: str, as_json: bool) -> None:
    """Compare the variants of a step: sent, opened, replied, bounced and rates."""
    client = get_client()
    try:
        items = client.campaigns.sequences.variant_stats(campaign, sequence_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json([asdict(s) for s in items])
        return
    if not items:
        click.echo("No variants.")
        return
    # Open % is over the sends that carried the open pixel ("Tracked");
    # a variant that was never tracked reads "Not tracked", not 0.
    print_table(items, ["Label", "Sent", "Tracked", "Opened", "Replied", "Bounced", "Open %", "Reply %"],
                {"Label": "label", "Sent": "sent", "Tracked": "tracked_sent", "Opened": "opened",
                 "Replied": "replied", "Bounced": "bounced",
                 "Open %": lambda s: "Not tracked" if s.open_rate is None else s.open_rate,
                 "Reply %": "reply_rate"})
