"""CLI command tests using Click's CliRunner.

For each new command group, invokes via the runner with a mocked SDK client
and asserts exit code 0 and that the right SDK method was called.

Patching strategy: each command module does `from ..client_factory import get_client`,
so we patch the name inside each command module (not in client_factory) to intercept
the call site.
"""

import sys
import os
from unittest.mock import MagicMock, create_autospec, patch

import pytest
from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach_cli.main import cli
from foxreach.types import (
    WarmupPoolEntry, WarmupStats, WarmupLog, WarmupTag,
    LeadFinderCredits, LeadFinderList, LeadFinderSavedSearch,
    ManagedInboxConfig, ManagedMailbox, ManagedOrder,
    TrackingDomain,
    EmailAccount, HealthPayload,
    LeadTag,
)
from foxreach.resources.campaigns import CampaignsResource
from foxreach.resources.email_accounts import EmailAccountsResource
from foxreach.resources.lead_finder import LeadFinderResource
from foxreach.resources.leads import LeadsResource
from foxreach.resources.managed_inboxes import ManagedInboxesResource


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_client():
    client = MagicMock()
    client.campaigns = create_autospec(CampaignsResource, instance=True)
    client.email_accounts = create_autospec(EmailAccountsResource, instance=True)
    client.lead_finder = create_autospec(LeadFinderResource, instance=True)
    client.leads = create_autospec(LeadsResource, instance=True)
    client.managed_inboxes = create_autospec(ManagedInboxesResource, instance=True)
    return client


def _account() -> EmailAccount:
    return EmailAccount(
        id="acc_1", email="test@example.com", provider="other",
        daily_limit=50, sent_today=0, is_active=True, warmup_enabled=False,
    )


# ---------------------------------------------------------------------------
# Warmup commands
# ---------------------------------------------------------------------------

class TestWarmupCommands:
    def test_pool_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.warmup.get_client") as mock_gc:
            client = _make_client()
            client.warmup.get_pool.return_value = []
            mock_gc.return_value = client
            result = runner.invoke(cli, ["warmup", "pool"])
        assert result.exit_code == 0, result.output
        client.warmup.get_pool.assert_called_once()

    def test_pool_calls_with_tag(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.warmup.get_client") as mock_gc:
            client = _make_client()
            client.warmup.get_pool.return_value = []
            mock_gc.return_value = client
            result = runner.invoke(cli, ["warmup", "pool", "--tag", "tag_abc"])
        assert result.exit_code == 0, result.output
        client.warmup.get_pool.assert_called_once_with(tag="tag_abc")

    def test_pool_json_output(self):
        runner = CliRunner()
        entry = WarmupPoolEntry(account_id="acc_1", email="a@b.com", health_score=None)
        with patch("foxreach_cli.commands.warmup.get_client") as mock_gc:
            client = _make_client()
            client.warmup.get_pool.return_value = [entry]
            mock_gc.return_value = client
            result = runner.invoke(cli, ["warmup", "pool", "--json"])
        assert result.exit_code == 0, result.output
        assert "acc_1" in result.output

    def test_stats_exit_0(self):
        runner = CliRunner()
        stats = WarmupStats(total_accounts=5, active_warmup_accounts=3,
                            total_sent=100, total_replied=10,
                            average_health_score=None, health_measured_accounts=0)
        with patch("foxreach_cli.commands.warmup.get_client") as mock_gc:
            client = _make_client()
            client.warmup.get_stats.return_value = stats
            mock_gc.return_value = client
            result = runner.invoke(cli, ["warmup", "stats"])
        assert result.exit_code == 0, result.output
        client.warmup.get_stats.assert_called_once()

    def test_stats_json_output(self):
        runner = CliRunner()
        stats = WarmupStats(total_accounts=2, active_warmup_accounts=1,
                            total_sent=50, total_replied=5,
                            average_health_score=72.5, health_measured_accounts=1)
        with patch("foxreach_cli.commands.warmup.get_client") as mock_gc:
            client = _make_client()
            client.warmup.get_stats.return_value = stats
            mock_gc.return_value = client
            result = runner.invoke(cli, ["warmup", "stats", "--json"])
        assert result.exit_code == 0, result.output
        assert "72.5" in result.output

    def test_logs_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.warmup.get_client") as mock_gc:
            client = _make_client()
            client.warmup.get_logs.return_value = []
            mock_gc.return_value = client
            result = runner.invoke(cli, ["warmup", "logs"])
        assert result.exit_code == 0, result.output
        client.warmup.get_logs.assert_called_once()

    def test_tags_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.warmup.get_client") as mock_gc:
            client = _make_client()
            client.warmup.get_tags.return_value = [WarmupTag(id="t1", name="Onboarding")]
            mock_gc.return_value = client
            result = runner.invoke(cli, ["warmup", "tags"])
        assert result.exit_code == 0, result.output
        client.warmup.get_tags.assert_called_once()


# ---------------------------------------------------------------------------
# Lead Finder commands
# ---------------------------------------------------------------------------

class TestLeadFinderCommands:
    def test_credits_exit_0(self):
        runner = CliRunner()
        creds = LeadFinderCredits(balance=50, monthly_included=100,
                                   search_pages_used_today=2, search_pages_allowed_today=10)
        with patch("foxreach_cli.commands.lead_finder.get_client") as mock_gc:
            client = _make_client()
            client.lead_finder.credits.return_value = creds
            mock_gc.return_value = client
            result = runner.invoke(cli, ["lead-finder", "credits"])
        assert result.exit_code == 0, result.output
        client.lead_finder.credits.assert_called_once()

    def test_credits_json_output(self):
        runner = CliRunner()
        creds = LeadFinderCredits(balance=75, monthly_included=200)
        with patch("foxreach_cli.commands.lead_finder.get_client") as mock_gc:
            client = _make_client()
            client.lead_finder.credits.return_value = creds
            mock_gc.return_value = client
            result = runner.invoke(cli, ["lead-finder", "credits", "--json"])
        assert result.exit_code == 0, result.output
        assert "75" in result.output

    def test_search_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.lead_finder.get_client") as mock_gc:
            client = _make_client()
            client.lead_finder.search.return_value = {"total": 0, "people": []}
            mock_gc.return_value = client
            result = runner.invoke(cli, ["lead-finder", "search", "--filters", "{}"])
        assert result.exit_code == 0, result.output
        client.lead_finder.search.assert_called_once()

    def test_lists_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.lead_finder.get_client") as mock_gc:
            client = _make_client()
            client.lead_finder.list_lead_finder_lists.return_value = []
            mock_gc.return_value = client
            result = runner.invoke(cli, ["lead-finder", "lists"])
        assert result.exit_code == 0, result.output
        client.lead_finder.list_lead_finder_lists.assert_called_once()

    def test_saved_searches_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.lead_finder.get_client") as mock_gc:
            client = _make_client()
            client.lead_finder.list_saved_searches.return_value = []
            mock_gc.return_value = client
            result = runner.invoke(cli, ["lead-finder", "saved-searches"])
        assert result.exit_code == 0, result.output
        client.lead_finder.list_saved_searches.assert_called_once()


# ---------------------------------------------------------------------------
# Managed Inboxes commands
# ---------------------------------------------------------------------------

class TestManagedInboxesCommands:
    def test_config_exit_0(self):
        runner = CliRunner()
        cfg = ManagedInboxConfig(platforms=[], max_mailboxes_per_domain=5,
                                  max_domains_per_order=10, registration_years=1,
                                  default_daily_limit=30)
        with patch("foxreach_cli.commands.managed_inboxes.get_client") as mock_gc:
            client = _make_client()
            client.managed_inboxes.config.return_value = cfg
            mock_gc.return_value = client
            result = runner.invoke(cli, ["managed-inboxes", "config"])
        assert result.exit_code == 0, result.output
        client.managed_inboxes.config.assert_called_once()

    def test_orders_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.managed_inboxes.get_client") as mock_gc:
            client = _make_client()
            client.managed_inboxes.list_orders.return_value = []
            mock_gc.return_value = client
            result = runner.invoke(cli, ["managed-inboxes", "orders"])
        assert result.exit_code == 0, result.output
        client.managed_inboxes.list_orders.assert_called_once()

    def test_mailboxes_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.managed_inboxes.get_client") as mock_gc:
            client = _make_client()
            client.managed_inboxes.list_mailboxes.return_value = []
            mock_gc.return_value = client
            result = runner.invoke(cli, ["managed-inboxes", "mailboxes"])
        assert result.exit_code == 0, result.output
        client.managed_inboxes.list_mailboxes.assert_called_once()


# ---------------------------------------------------------------------------
# Tracking Domains commands
# ---------------------------------------------------------------------------

class TestTrackingDomainsCommands:
    def test_list_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.tracking_domains.get_client") as mock_gc:
            client = _make_client()
            client.tracking_domains.list.return_value = {
                "domains": [], "defaultDomain": "track.foxreach.io", "configured": True
            }
            mock_gc.return_value = client
            result = runner.invoke(cli, ["tracking-domains", "list"])
        assert result.exit_code == 0, result.output
        client.tracking_domains.list.assert_called_once()

    def test_list_json_output(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.tracking_domains.get_client") as mock_gc:
            client = _make_client()
            client.tracking_domains.list.return_value = {
                "domains": [{"id": "td_1", "domain": "track.example.com", "status": "verified"}],
                "defaultDomain": "track.foxreach.io",
            }
            mock_gc.return_value = client
            result = runner.invoke(cli, ["tracking-domains", "list", "--json"])
        assert result.exit_code == 0, result.output
        assert "track.foxreach.io" in result.output


# ---------------------------------------------------------------------------
# Accounts extended commands
# ---------------------------------------------------------------------------

class TestAccountsExtendedCommands:
    def test_create_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.accounts.get_client") as mock_gc:
            client = _make_client()
            client.email_accounts.create.return_value = _account()
            mock_gc.return_value = client
            result = runner.invoke(cli, [
                "accounts", "create",
                "--email", "test@example.com",
                "--password", "pass123",
                "--smtp-host", "smtp.test.com",
                "--smtp-port", "587",
                "--imap-host", "imap.test.com",
                "--imap-port", "993",
            ])
        assert result.exit_code == 0, result.output
        client.email_accounts.create.assert_called_once()

    def test_health_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.accounts.get_client") as mock_gc:
            client = _make_client()
            client.email_accounts.health.return_value = HealthPayload(health_score=None, warmup_enabled=True)
            mock_gc.return_value = client
            result = runner.invoke(cli, ["accounts", "health", "acc_1"])
        assert result.exit_code == 0, result.output
        client.email_accounts.health.assert_called_once_with("acc_1")

    def test_health_json_shows_null_score(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.accounts.get_client") as mock_gc:
            client = _make_client()
            client.email_accounts.health.return_value = HealthPayload(health_score=None)
            mock_gc.return_value = client
            result = runner.invoke(cli, ["accounts", "health", "acc_1", "--json"])
        assert result.exit_code == 0, result.output
        assert "null" in result.output

    def test_enable_warmup_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.accounts.get_client") as mock_gc:
            client = _make_client()
            client.email_accounts.enable_warmup.return_value = _account()
            mock_gc.return_value = client
            result = runner.invoke(cli, ["accounts", "enable-warmup", "acc_1"])
        assert result.exit_code == 0, result.output
        client.email_accounts.enable_warmup.assert_called_once_with("acc_1")

    def test_disable_warmup_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.accounts.get_client") as mock_gc:
            client = _make_client()
            client.email_accounts.disable_warmup.return_value = _account()
            mock_gc.return_value = client
            result = runner.invoke(cli, ["accounts", "disable-warmup", "acc_1"])
        assert result.exit_code == 0, result.output
        client.email_accounts.disable_warmup.assert_called_once_with("acc_1")

    def test_warmup_detail_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.accounts.get_client") as mock_gc:
            client = _make_client()
            client.email_accounts.warmup_detail.return_value = {"progress": 5}
            mock_gc.return_value = client
            result = runner.invoke(cli, ["accounts", "warmup", "acc_1"])
        assert result.exit_code == 0, result.output
        client.email_accounts.warmup_detail.assert_called_once_with("acc_1")


# ---------------------------------------------------------------------------
# Leads tags command
# ---------------------------------------------------------------------------

class TestLeadsTagsCommand:
    def test_tags_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.leads.get_client") as mock_gc:
            client = _make_client()
            client.leads.list_tags.return_value = [LeadTag(name="hot", count=5)]
            mock_gc.return_value = client
            result = runner.invoke(cli, ["leads", "tags"])
        assert result.exit_code == 0, result.output
        client.leads.list_tags.assert_called_once()

    def test_tags_json_output(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.leads.get_client") as mock_gc:
            client = _make_client()
            client.leads.list_tags.return_value = [LeadTag(name="hot", count=5)]
            mock_gc.return_value = client
            result = runner.invoke(cli, ["leads", "tags", "--json"])
        assert result.exit_code == 0, result.output
        assert "hot" in result.output
        assert "5" in result.output


# ---------------------------------------------------------------------------
# New commands: 14 missing routes (item 7)
# ---------------------------------------------------------------------------

class TestCampaignsNewCommands:
    def test_list_leads_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.campaigns.get_client") as mock_gc:
            client = _make_client()
            client.campaigns.list_leads.return_value = {"data": [], "meta": {}}
            mock_gc.return_value = client
            result = runner.invoke(cli, ["campaigns", "list-leads", "cmp_1"])
        assert result.exit_code == 0, result.output
        client.campaigns.list_leads.assert_called_once()

    def test_list_accounts_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.campaigns.get_client") as mock_gc:
            client = _make_client()
            client.campaigns.list_accounts.return_value = {"data": []}
            mock_gc.return_value = client
            result = runner.invoke(cli, ["campaigns", "list-accounts", "cmp_1"])
        assert result.exit_code == 0, result.output
        client.campaigns.list_accounts.assert_called_once_with("cmp_1")

    def test_esp_mix_exit_0(self):
        runner = CliRunner()
        mix = {"enabled": True, "senders": {"google": 2, "microsoft": 1, "other": 0},
               "leads": {"google": 5, "microsoft": 3, "other": 1, "unresolved": 1},
               "total_leads": 10, "resolved_pct": 90}  # what the SDK returns (snake_case)
        with patch("foxreach_cli.commands.campaigns.get_client") as mock_gc:
            client = _make_client()
            client.campaigns.get_esp_mix.return_value = {"data": mix}
            mock_gc.return_value = client
            result = runner.invoke(cli, ["campaigns", "esp-mix", "cmp_1"])
        assert result.exit_code == 0, result.output
        client.campaigns.get_esp_mix.assert_called_once_with("cmp_1")
        assert "Provider matching: on" in result.output
        assert "10 leads, 90% looked up" in result.output


class TestLeadsProviderCommands:
    def test_list_passes_provider(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.leads.get_client") as mock_gc:
            client = _make_client()
            client.leads.list.return_value = MagicMock(data=[], meta=None)
            mock_gc.return_value = client
            result = runner.invoke(cli, ["leads", "list", "--provider", "gateway"])
        assert result.exit_code == 0, result.output
        assert client.leads.list.call_args.kwargs["provider"] == "gateway"

    def test_list_rejects_unknown_provider(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.leads.get_client") as mock_gc:
            mock_gc.return_value = _make_client()
            result = runner.invoke(cli, ["leads", "list", "--provider", "aol"])
        assert result.exit_code != 0
        assert "Invalid value" in result.output

    def test_providers_exit_0(self):
        runner = CliRunner()
        summary = {"counts": {"google": 5, "microsoft": 3, "zoho": 0, "yahoo": 0, "godaddy": 0, "other": 1, "unresolved": 1},
                   "gateway": 2, "total": 10, "resolved_pct": 90}
        with patch("foxreach_cli.commands.leads.get_client") as mock_gc:
            client = _make_client()
            client.leads.providers.return_value = {"data": summary}
            mock_gc.return_value = client
            result = runner.invoke(cli, ["leads", "providers"])
        assert result.exit_code == 0, result.output
        client.leads.providers.assert_called_once_with()
        assert "2 behind a security gateway" in result.output
        assert "90% checked" in result.output


class TestAccountsGoogleOAuthCommand:
    def test_google_oauth_start_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.accounts.get_client") as mock_gc:
            client = _make_client()
            client.email_accounts.google_oauth_start.return_value = {"url": "https://accounts.google.com/..."}
            mock_gc.return_value = client
            result = runner.invoke(cli, ["accounts", "google-oauth-start"])
        assert result.exit_code == 0, result.output
        client.email_accounts.google_oauth_start.assert_called_once()


class TestLeadFinderNewCommands:
    def test_filter_options_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.lead_finder.get_client") as mock_gc:
            client = _make_client()
            client.lead_finder.filter_options.return_value = {"industries": []}
            mock_gc.return_value = client
            result = runner.invoke(cli, ["lead-finder", "filter-options"])
        assert result.exit_code == 0, result.output
        client.lead_finder.filter_options.assert_called_once()

    def test_count_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.lead_finder.get_client") as mock_gc:
            client = _make_client()
            client.lead_finder.count.return_value = {"total": 42}
            mock_gc.return_value = client
            result = runner.invoke(cli, ["lead-finder", "count", "--filters", '{"jobTitles":["CTO"]}'])
        assert result.exit_code == 0, result.output
        client.lead_finder.count.assert_called_once()

    def test_companies_count_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.lead_finder.get_client") as mock_gc:
            client = _make_client()
            client.lead_finder.count_companies.return_value = {"total": 10}
            mock_gc.return_value = client
            result = runner.invoke(cli, ["lead-finder", "companies-count", "--filters", "{}"])
        assert result.exit_code == 0, result.output
        client.lead_finder.count_companies.assert_called_once()

    def test_companies_search_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.lead_finder.get_client") as mock_gc:
            client = _make_client()
            client.lead_finder.search_companies.return_value = {"total": 0, "companies": []}
            mock_gc.return_value = client
            result = runner.invoke(cli, ["lead-finder", "companies-search", "--filters", "{}"])
        assert result.exit_code == 0, result.output
        client.lead_finder.search_companies.assert_called_once()

    def test_add_to_leads_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.lead_finder.get_client") as mock_gc:
            client = _make_client()
            client.lead_finder.add_to_leads.return_value = {"added": 1}
            mock_gc.return_value = client
            result = runner.invoke(cli, ["lead-finder", "add-to-leads", "--reveal-ids", "rev_1,rev_2"])
        assert result.exit_code == 0, result.output
        client.lead_finder.add_to_leads.assert_called_once()

    def test_reveals_get_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.lead_finder.get_client") as mock_gc:
            client = _make_client()
            from foxreach.resources.lead_finder import RevealBatch
            client.lead_finder.get_reveal_batch.return_value = RevealBatch(
                batch_id="bat_1", reveals=[], pending=0, found=0, not_found=0, errors=0, balance=50
            )
            mock_gc.return_value = client
            result = runner.invoke(cli, ["lead-finder", "reveals-get", "bat_1"])
        assert result.exit_code == 0, result.output
        client.lead_finder.get_reveal_batch.assert_called_once_with("bat_1")


class TestLeadsImportCommand:
    def test_import_exit_0(self, tmp_path):
        csv_file = tmp_path / "leads.csv"
        csv_file.write_text("email\ntest@example.com\n")
        runner = CliRunner()
        with patch("foxreach_cli.commands.leads.get_client") as mock_gc:
            client = _make_client()
            from foxreach.resources.leads import BulkImportResult
            client.leads.bulk_import.return_value = BulkImportResult(created=1)
            mock_gc.return_value = client
            result = runner.invoke(cli, [
                "leads", "import",
                "--file", str(csv_file),
                "--mapping", '{"email": "email"}',
            ])
        assert result.exit_code == 0, result.output
        client.leads.bulk_import.assert_called_once()

    def test_import_custom_column(self, tmp_path):
        csv_file = tmp_path / "leads.csv"
        csv_file.write_text("Email,z123,Notes\na@x.io,v1,n1\nb@x.io,,n2\n")
        runner = CliRunner()
        with patch("foxreach_cli.commands.leads.get_client") as mock_gc:
            client = _make_client()
            from foxreach.resources.leads import BulkImportResult
            client.leads.bulk_import.return_value = BulkImportResult(created=2)
            mock_gc.return_value = client
            result = runner.invoke(cli, [
                "leads", "import", "--file", str(csv_file),
                "--mapping", '{"Email": "email", "z123": "custom:p234"}',
            ])
        assert result.exit_code == 0, result.output
        leads = client.leads.bulk_import.call_args.args[0]
        assert [ld.custom_fields for ld in leads] == [{"p234": "v1"}, None]


class TestManagedInboxesNewCommands:
    def test_domains_search_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.managed_inboxes.get_client") as mock_gc:
            client = _make_client()
            client.managed_inboxes.search_domains.return_value = {"query": "acme", "suggestions": []}
            mock_gc.return_value = client
            result = runner.invoke(cli, ["managed-inboxes", "domains-search", "acme"])
        assert result.exit_code == 0, result.output
        client.managed_inboxes.search_domains.assert_called_once_with("acme")

    def test_domains_suggest_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.managed_inboxes.get_client") as mock_gc:
            client = _make_client()
            client.managed_inboxes.suggest_domains.return_value = {"domain": "acme", "items": []}
            mock_gc.return_value = client
            result = runner.invoke(cli, ["managed-inboxes", "domains-suggest", "acme.com"])
        assert result.exit_code == 0, result.output
        client.managed_inboxes.suggest_domains.assert_called_once()

    def test_quote_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.managed_inboxes.get_client") as mock_gc:
            client = _make_client()
            client.managed_inboxes.quote_order.return_value = {"oneTimeCents": 1200}
            mock_gc.return_value = client
            order_json = '{"redirectUrl":"https://example.com","domains":[{"name":"a.com","platform":"google","mailboxes":[{"firstName":"J","lastName":"S","username":"j"}]}]}'
            result = runner.invoke(cli, ["managed-inboxes", "quote", "--data", order_json])
        assert result.exit_code == 0, result.output
        client.managed_inboxes.quote_order.assert_called_once()

    def test_get_order_exit_0(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.managed_inboxes.get_client") as mock_gc:
            client = _make_client()
            client.managed_inboxes.get_order.return_value = ManagedOrder(id="ord_1", status="paid")
            mock_gc.return_value = client
            result = runner.invoke(cli, ["managed-inboxes", "get-order", "ord_1"])
        assert result.exit_code == 0, result.output
        client.managed_inboxes.get_order.assert_called_once_with("ord_1")


class TestSpeckedMocks:
    def test_spec_raises_on_nonexistent_method(self):
        from unittest.mock import MagicMock
        client = _make_client()
        try:
            _ = client.campaigns.nonexistent_method_xyz
            raise AssertionError("Should have raised AttributeError for nonexistent method")
        except AttributeError:
            pass


class TestLeadsCustomFields:
    def test_create_with_custom(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.leads.get_client") as mock_gc:
            client = _make_client()
            mock_gc.return_value = client
            result = runner.invoke(cli, ["leads", "create", "--email", "a@x.io", "--custom", "p234=Q3", "--custom", "note=a=b"])
        assert result.exit_code == 0, result.output
        assert client.leads.create.call_args.args[0].custom_fields == {"p234": "Q3", "note": "a=b"}

    def test_create_rejects_malformed_custom(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.leads.get_client") as mock_gc:
            mock_gc.return_value = _make_client()
            result = runner.invoke(cli, ["leads", "create", "--email", "a@x.io", "--custom", "nokey"])
        assert result.exit_code == 1
        assert "KEY=VALUE" in result.output

    def test_update_merges_custom(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.leads.get_client") as mock_gc:
            client = _make_client()
            client.leads.get.return_value = MagicMock(custom_fields={"keep": "k", "p234": "old", "drop": "d"})
            mock_gc.return_value = client
            result = runner.invoke(cli, ["leads", "update", "l1", "--custom", "p234=new", "--unset-custom", "drop"])
        assert result.exit_code == 0, result.output
        assert client.leads.update.call_args.args[1].custom_fields == {"keep": "k", "p234": "new"}

    def test_update_without_custom_leaves_custom_fields_alone(self):
        runner = CliRunner()
        with patch("foxreach_cli.commands.leads.get_client") as mock_gc:
            client = _make_client()
            mock_gc.return_value = client
            result = runner.invoke(cli, ["leads", "update", "l1", "--company", "Acme"])
        assert result.exit_code == 0, result.output
        client.leads.get.assert_not_called()
        assert client.leads.update.call_args.args[1].custom_fields is None
class TestSnakeCaseHumanOutput:
    """The SDK snake-cases every response key (_http._keys_to_snake), so the
    human-readable output must read snake_case keys, not camelCase."""

    def test_inbox_stats_reads_snake_case(self):
        runner = CliRunner()
        stats = {"total": 9, "unread": 2, "interested": 3, "not_interested": 4,
                 "out_of_office": 5, "uncategorized": 1, "total_sent": 120}
        with patch("foxreach_cli.commands.inbox.get_client") as mock_gc:
            client = _make_client()
            client.inbox.stats.return_value = stats
            mock_gc.return_value = client
            result = runner.invoke(cli, ["inbox", "stats"])
        assert result.exit_code == 0, result.output
        assert "Not Interested: 4" in result.output
        assert "Out of Office:  5" in result.output
        assert "Total Sent:     120" in result.output

    def test_conversation_shows_sender(self):
        runner = CliRunner()
        convo = {"messages": [{"direction": "inbound", "timestamp": "2026-11-02T10:00:00",
                               "from_email": "jane@acme.com", "subject": "Re: hello"}]}
        with patch("foxreach_cli.commands.inbox.get_client") as mock_gc:
            client = _make_client()
            client.inbox.get_conversation.return_value = convo
            mock_gc.return_value = client
            result = runner.invoke(cli, ["inbox", "conversation", "rpl_1"])
        assert result.exit_code == 0, result.output
        assert "jane@acme.com" in result.output

    def test_lead_activity_shows_campaign(self):
        runner = CliRunner()
        activity = {"activities": [{"timestamp": "2026-11-02T10:00:00", "type": "email_sent",
                                    "subject": "Hello", "campaign_name": "Q4 Outreach"}]}
        with patch("foxreach_cli.commands.leads.get_client") as mock_gc:
            client = _make_client()
            client.leads.activity.return_value = activity
            mock_gc.return_value = client
            result = runner.invoke(cli, ["leads", "activity", "lead_1"])
        assert result.exit_code == 0, result.output
        assert "Q4 Outreach" in result.output
