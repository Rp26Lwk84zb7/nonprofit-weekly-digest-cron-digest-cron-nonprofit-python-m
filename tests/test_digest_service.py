from digest_service import (
    CampaignReport,
    DigestRequest,
    DonorReceipt,
    VolunteerReminder,
    build_digest,
)


def test_digest_is_sent_when_receipt_or_reminder_is_pending() -> None:
    request = DigestRequest(
        week="2026-W43",
        receipts=(DonorReceipt("Asha", 1200), DonorReceipt("Bo", 900, True)),
        reminders=(VolunteerReminder("Kai", "soup kitchen", True),),
        reports=(),
    )

    digest = build_digest(request)

    assert digest is not None
    assert "Receipts to send: 1" in digest
    assert "Volunteer reminders: 0" in digest

