# Webhook Signature Failures After Secret Rotation

## Symptoms
Spike in HTTP 401 responses on `/webhooks/payments` with log error `ERR_ACME_SIG_MISMATCH` immediately following a scheduled secret rotation.

## Triage Steps
1. Check AWS Secrets Manager under `prod/acme/payments/webhook-secret` to verify the active version stage (`AWSCURRENT` vs `AWSPREVIOUS`).
2. Confirm the `acme-webhook-ingestor` deployment has reloaded its secret cache (cache TTL is 300 seconds).
3. Verify dual-secret validation is enabled (`ENABLE_DUAL_WEBHOOK_SECRET=true`) so in-flight webhooks signed with the previous secret are accepted during the 24-hour rotation window.
4. If pods are still serving stale secrets, run a rolling restart: `kubectl rollout restart deploy/acme-webhook-ingestor -n acme-prod`.
5. Replay failed events from the gateway dashboard once HTTP 200 rates return above 99%.

## Escalation
- If signature failures persist more than 15 minutes after restart, roll back to `AWSPREVIOUS` and notify the Acme Security team in `#acme-sec-ops`.