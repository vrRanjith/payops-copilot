# Settlement Delays

## Symptoms
Expected bank payout has not arrived in Globex's primary operating account by 2:00 PM local time on the scheduled payout date.

## Standard Cycle
Globex operates on a **T+2 business day** settlement cycle for domestic card payments and **T+4 business days** for international cards. Bank holidays shift the payout to the next business day.

## Triage Steps
1. Open the gateway Settlements dashboard and check the batch status (`processed`, `on_hold`, or `failed`).
2. Check if Globex's rolling reserve threshold (5% of monthly GMV) was triggered due to a dispute spike.
3. Verify the UTR / trace number in the `globex-treasury-recon` dashboard against the bank's incoming wire feed.
4. If status is `on_hold`, check for pending KYC or compliance document requests in the gateway portal.
5. Export the settlement batch CSV and attach it to a Jira ticket in the `GLX-FIN` project.

## Escalation
- Any delayed settlement batch exceeding $25,000 must be escalated to the Globex Treasury Director within 2 hours of detection.