from __future__ import annotations

import csv
import sys
from typing import Optional

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_error, print_json, print_success


@click.group()
def verification() -> None:
    """Verify email deliverability before sending."""


@verification.command("credits")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def verification_credits(as_json: bool) -> None:
    """Show verification credit balance."""
    client = get_client()
    try:
        result = client.verification.credits()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(result)
        return
    click.echo(f"  Balance:   {result.get('balance', 0):,}")
    if result.get("expires_at", result.get("expiresAt")):
        click.echo(f"  Expires:   {result.get('expires_at', result.get('expiresAt'))}")


@verification.command("check")
@click.argument("email")
def verification_check(email: str) -> None:
    """Show the last stored verification result for an address. Spends no credit."""
    client = get_client()
    try:
        result = client.verification.get(email)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@verification.command("verify")
@click.argument("email")
@click.option("--lead-id", default=None, help="Persist result on this lead")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def verification_verify(email: str, lead_id: Optional[str], as_json: bool) -> None:
    """Verify a single email address."""
    client = get_client()
    try:
        result = client.verification.verify(email, lead_id=lead_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(result)
        return
    click.echo(f"  {result.get('email'):40s}  quality={result.get('quality'):8s}  result={result.get('result')}")


@verification.command("verify-bulk")
@click.option("--input", "input_path", required=True, type=click.Path(exists=True, dir_okay=False), help="CSV file with an 'email' column")
@click.option("--output", "output_path", required=True, type=click.Path(dir_okay=False), help="Output CSV with quality + result columns appended")
@click.option("--email-column", default="email", help="Column name containing the email (default: email)")
@click.option("--batch-size", default=500, type=int, show_default=True, help="Emails per API call (max 10,000)")
@click.option("--drop", "drop_filter", default=None, help="Comma-separated quality values to omit from output (e.g. 'bad,unknown')")
def verification_verify_bulk(
    input_path: str,
    output_path: str,
    email_column: str,
    batch_size: int,
    drop_filter: Optional[str],
) -> None:
    """Verify a CSV of emails and write a new CSV with quality/result columns appended."""
    if batch_size < 1 or batch_size > 10_000:
        print_error("--batch-size must be between 1 and 10000")
        sys.exit(1)

    drop_qualities = {q.strip().lower() for q in (drop_filter or "").split(",") if q.strip()}

    # Read input rows preserving order + columns.
    with open(input_path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        if email_column not in (reader.fieldnames or []):
            print_error(f"input CSV is missing column '{email_column}'. Columns: {reader.fieldnames}")
            sys.exit(1)
        rows = list(reader)
        original_fields = list(reader.fieldnames or [])

    emails = [(i, (r.get(email_column) or "").strip()) for i, r in enumerate(rows)]
    valid = [(i, e) for i, e in emails if e and "@" in e]
    skipped = len(emails) - len(valid)

    if not valid:
        print_error("No valid emails found in input")
        sys.exit(1)

    click.echo(f"Verifying {len(valid):,} emails ({skipped:,} skipped — empty/invalid format) in batches of {batch_size}...")

    client = get_client()
    results_by_index: dict[int, dict] = {}
    total_credits = 0
    bar_total = (len(valid) + batch_size - 1) // batch_size

    with click.progressbar(length=bar_total, label="batches") as bar:
        for start in range(0, len(valid), batch_size):
            chunk = valid[start : start + batch_size]
            try:
                result = client.verification.verify_bulk([e for _, e in chunk])
            except FoxReachError as e:
                print_error(f"Batch {start // batch_size + 1} failed: {e}")
                sys.exit(1)
            total_credits += int(result.get("credits_used", result.get("creditsUsed", 0)))
            for (idx, _email), payload in zip(chunk, result.get("results", [])):
                results_by_index[idx] = payload
            bar.update(1)

    out_fields = original_fields + ["verification_quality", "verification_result", "verification_did_you_mean"]
    written = 0
    dropped_count = 0
    with open(output_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=out_fields)
        writer.writeheader()
        for i, row in enumerate(rows):
            res = results_by_index.get(i)
            quality = (res or {}).get("quality") or ""
            if quality.lower() in drop_qualities:
                dropped_count += 1
                continue
            row["verification_quality"] = quality
            row["verification_result"] = (res or {}).get("result") or ""
            row["verification_did_you_mean"] = (res or {}).get("did_you_mean", (res or {}).get("didYouMean")) or ""
            writer.writerow(row)
            written += 1

    print_success(
        f"Wrote {written:,} rows to {output_path} "
        f"(dropped {dropped_count:,} matching --drop, skipped {skipped:,} unverifiable, used {total_credits:,} credits)."
    )
