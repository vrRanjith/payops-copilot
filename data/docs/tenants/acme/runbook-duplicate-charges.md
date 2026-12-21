# Duplicate Charge Investigation

## Symptoms
Customer reports being charged twice for the same checkout session within a 5-minute window.

## Triage Steps
1. Query the `acme_ledger_entries` table by `customer_id` and `amount` for the last 24 hours.
2. Compare the `idempotency_key` on both gateway attempts. Identical keys indicate a gateway bug; different keys indicate a client-side retry bug in Acme Checkout.
3. Check whether one of the charges is only an authorization hold (`authorized` but not `captured`). Authorization holds auto-release in 7 business days and do not require a refund.
4. If both charges are `captured`, issue a full refund on the second `gateway_payment_id` with reason `ACME_DUP_CHARGE`.
5. Tag the support ticket with `dup-charge-verified` so it is included in the weekly Friday reconciliation report.

## Escalation
- Refunds above $500 require approval from the Acme Finance Lead before execution.