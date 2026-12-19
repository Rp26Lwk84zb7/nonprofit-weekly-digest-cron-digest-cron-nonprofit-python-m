"""Weekly nonprofit digest: a schedule and a visible recipient decision."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from infrai_client import InfraiNamespace, infrai_from_environment


@dataclass(frozen=True)
class DonorReceipt:
    donor: str
    amount_cents: int
    receipt_sent: bool = False


@dataclass(frozen=True)
class VolunteerReminder:
    volunteer: str
    shift: str
    confirmed: bool = False


@dataclass(frozen=True)
class CampaignReport:
    campaign: str
    gifts_cents: int
    target_cents: int


@dataclass(frozen=True)
class DigestRequest:
    week: str
    receipts: tuple[DonorReceipt, ...]
    reminders: tuple[VolunteerReminder, ...]
    reports: tuple[CampaignReport, ...]


def build_digest(request: DigestRequest) -> str | None:
    """Return a digest only when there is fresh work for the nonprofit team."""
    pending_receipts = [r for r in request.receipts if not r.receipt_sent]
    open_reminders = [r for r in request.reminders if not r.confirmed]
    report_lines = [f"{r.campaign}: {r.gifts_cents}/{r.target_cents} cents" for r in request.reports]
    if not pending_receipts and not open_reminders and not report_lines:
        return None
    lines = [f"Nonprofit digest for {request.week}"]
    lines.append(f"Receipts to send: {len(pending_receipts)}")
    lines.append(f"Volunteer reminders: {len(open_reminders)}")
    lines.extend(f"Campaign report: {line}" for line in report_lines)
    return "\n".join(lines)


def schedule_digest(infrai: InfraiNamespace, webhook_url: str) -> str:
    result = infrai.cron.create("0 9 * * 1", webhook_url)
    return str(result["job_id"])


def recent_schedule_runs(infrai: InfraiNamespace, job_id: str) -> list[dict[str, object]]:
    result = infrai.cron.runs.list(job_id)
    return list(result.get("items") or [])


def sample_request() -> DigestRequest:
    return DigestRequest(
        week="2026-W43",
        receipts=(DonorReceipt("Mina", 2500), DonorReceipt("Luis", 1800, True)),
        reminders=(VolunteerReminder("Jo", "food bank Saturday"),),
        reports=(CampaignReport("winter pantry", 72500, 100000),),
    )


if __name__ == "__main__":
    request = sample_request()
    print(build_digest(request) or "No digest to send")
    if "INFRAI_API_KEY" in __import__("os").environ:
        infrai = infrai_from_environment()
        webhook = __import__("os").environ.get("DIGEST_WEBHOOK_URL", "https://example.org/digest/weekly")
        print(f"Scheduled job: {schedule_digest(infrai, webhook)}")
