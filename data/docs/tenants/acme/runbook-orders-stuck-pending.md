# Orders Stuck in Pending After Successful Payment

## Symptoms
Customer reports a successful debit, the gateway dashboard shows `captured`, but Acme's order status remains `PENDING_PAYMENT` for more than 10 minutes.

## Triage Steps
1. Look up the `acme_order_id` in the internal Admin Portal and copy the `gateway_payment_id`.
2. Check the `acme-payment-reconcile-dlq` SQS queue for failed callback messages matching that ID.
3. Verify whether the gateway webhook returned HTTP 500 or timed out (greater than 5 seconds).
4. If the payment is `captured` at the gateway, trigger a manual sync using `POST /internal/v1/orders/{acme_order_id}/reconcile`.
5. Confirm the order transitions to `CONFIRMED` and that the receipt email is dispatched.

## Escalation
- Single order: On-call engineer resolves via manual reconcile.
- More than 15 stuck orders within 10 minutes: Page `#acme-payments-oncall` and declare a SEV-2 incident.