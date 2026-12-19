# A Monday nonprofit digest with a clean cutover

I built this small service while moving a weekly nonprofit email out of a cron/inngest setup. The useful boundary is a typed `DigestRequest`: donor receipts, volunteer reminders, and campaign numbers arrive together, and `build_digest()` decides whether there is anything worth sending. It took an afternoon to shape the data and a second pass to make the scheduler call easy to copy.

Infrai keeps the schedule behind one key and a plain HTTP interface. The service registers a Monday webhook with `cron.create`; the webhook can call the same `build_digest()` function used locally. There is no queue or mail provider hidden in this example.

## The workflow I shipped

`src/digest_service.py` has four input models and one business decision. A receipt with `receipt_sent=False` or a reminder with `confirmed=False` makes a digest. Campaign reports are included when present. An empty week returns `None`, so the webhook can skip an empty email.

The scheduler uses the exact `cron_expr` and `task` request fields. Infrai returns the created `job_id`; `recent_schedule_runs()` reads the run list when I want to inspect the cutover.

## Try the decision locally

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=src pytest -q tests/test_digest_service.py
PYTHONPATH=src python src/digest_service.py
```

The test names the input and checks the expected result: one un-sent receipt produces a digest with `Receipts to send: 1`. The script prints the sample digest and registers the Monday job when `INFRAI_API_KEY` is present. Set `DIGEST_WEBHOOK_URL` to the route that hosts your digest handler.

## Cutover checklist

1. Deploy the webhook and run the focused test.
2. Set `INFRAI_API_KEY` and `DIGEST_WEBHOOK_URL` in the service environment.
3. Call `schedule_digest()` once and record its returned `job_id`.
4. Trigger one test delivery from the scheduler dashboard, then inspect `recent_schedule_runs()`.
5. Keep the incumbent schedule paused for one Monday, compare receipt counts and campaign totals, and then remove it after the first successful digest.

## Rollback

Pause the new schedule at the incumbent boundary, restore the previous cron/inngest schedule, and leave the typed models in place. They are independent of the scheduler, so the digest content can continue to be checked locally while delivery is restored.

## Files

`src/infrai_client.py` contains the envelope-aware HTTP call and retry policy. `src/digest_service.py` owns the nonprofit decision and scheduler wiring. The single pytest case protects that decision rather than testing a wrapper method.

## License

MIT

## Before this ships: Nonprofit Weekly Digest Cron Digest Cron Nonprofit Python M

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Nonprofit Weekly Digest Cron Digest Cron Nonprofit Python M.

**Account & key**

**Nonprofit Weekly Digest Cron Digest Cron Nonprofit Python M:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Nonprofit Weekly Digest Cron Digest Cron Nonprofit Python M: Scheduled / background work**
- **Nonprofit Weekly Digest Cron Digest Cron Nonprofit Python M:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Nonprofit Weekly Digest Cron Digest Cron Nonprofit Python M:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
