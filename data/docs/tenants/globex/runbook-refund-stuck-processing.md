# Refund Stuck in Processing

## Symptoms
A customer refund remains in `PROCESSING` state in Globex's Order Management System (OMS) for more than 48 hours.

## Triage Steps
1. Retrieve the `globex_refund_id` and `gateway_refund_id` from the OMS refund tab.
2. Inspect the `globex-refund-poller` cron job logs (runs every 30 minutes) to see if status polling is failing with HTTP 429 rate limits.
3. Query the gateway refund API directly to check the actual status (`pending`, `succeeded`, or `failed`).
4. If the gateway shows `succeeded` with an ARN (Acquirer Reference Number), update the OMS record manually and send the ARN to the customer so they can trace it with their issuing bank.
5. If the gateway shows `failed` due to an expired card, route the ticket to `globex-manual-payouts` for an alternate bank transfer.

## Escalation
- If more than 20 refunds are stuck in `PROCESSING` simultaneously, escalate to `#globex-payments-eng` to check gateway API health.