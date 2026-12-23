"""K7: Excel's "CSV UTF-8" starts with a byte order mark, which became part of
the first column's name, so that column was not found."""
import csv
import json
import os
import sys
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach_cli.main import cli

BOM = b"\xef\xbb\xbf"


def test_leads_import_keeps_the_first_column(tmp_path):
    from foxreach.resources.leads import BulkImportResult

    for start in (BOM, b""):
        src = tmp_path / "leads.csv"
        src.write_bytes(start + "email,firstName\r\na@x.io,Zoë\r\n".encode())
        with patch("foxreach_cli.commands.leads.get_client") as gc:
            gc.return_value.leads.bulk_import.return_value = BulkImportResult(created=1)
            result = CliRunner().invoke(cli, [
                "leads", "import", "--file", str(src), "--mapping", json.dumps({"email": "email", "firstName": "first_name"}),
            ])
        assert result.exit_code == 0, result.output
        [lead] = gc.return_value.leads.bulk_import.call_args.args[0]
        assert (lead.email, lead.first_name) == ("a@x.io", "Zoë")


def test_verify_csv_finds_the_email_column(tmp_path):
    src, out = tmp_path / "in.csv", tmp_path / "out.csv"
    src.write_bytes(BOM + b"email,name\r\na@x.io,A\r\n")
    client = MagicMock()
    client.verification.verify_bulk.return_value = {"results": [{"quality": "good", "result": "ok"}]}
    with patch("foxreach_cli.commands.verification.get_client", return_value=client):
        result = CliRunner().invoke(cli, ["verification", "verify-bulk", "--input", str(src), "--output", str(out)])
    assert result.exit_code == 0, result.output
    [row] = csv.DictReader(out.open(encoding="utf-8"))
    assert row["email"] == "a@x.io" and row["verification_quality"] == "good"


def test_leads_import_undoes_the_quote_of_a_foxreach_export(tmp_path):
    from foxreach.resources.leads import BulkImportResult

    src = tmp_path / "leads.csv"
    src.write_text("email,phone,note,name\na@x.io,'+1 555,'@handle,'t Hooft\n")
    with patch("foxreach_cli.commands.leads.get_client") as gc:
        gc.return_value.leads.bulk_import.return_value = BulkImportResult(created=1)
        result = CliRunner().invoke(cli, ["leads", "import", "--file", str(src), "--mapping", json.dumps(
            {"email": "email", "phone": "phone", "note": "custom:Note", "name": "last_name"})])
    assert result.exit_code == 0, result.output
    [lead] = gc.return_value.leads.bulk_import.call_args.args[0]
    assert (lead.phone, lead.custom_fields, lead.last_name) == ("+1 555", {"Note": "@handle"}, "'t Hooft")
