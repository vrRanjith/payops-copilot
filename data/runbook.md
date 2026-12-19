
# Razorpay API – Test Runbook

**Document:** Razorpay API Integration Test Runbook  
**Environment:** Development / Staging  
**Payment Gateway:** Razorpay  
**Currency:** INR  
**Mode:** Test Mode  
**Status:** Draft

---

## 1. Objective

This document defines the test scenarios and validation steps for verifying the Razorpay payment gateway integration with our application APIs.

The objectives are to ensure:

- Razorpay API authentication works correctly.
- Payment orders are created successfully.
- Checkout integration works as expected.
- Payment success and failure scenarios are handled correctly.
- Payment signatures are verified securely.
- Webhooks are received and processed correctly.
- Duplicate payment notifications do not result in duplicate transactions.
- Refund processing works as expected.
- Internal payment and order statuses remain consistent.

## 2. Environment Configuration

Use Razorpay Test Mode credentials for all development and staging tests.

### Environment Variables

```env
RAZORPAY_KEY_ID=rzp_test_xxxxxxxxxxxx
RAZORPAY_KEY_SECRET=xxxxxxxxxxxxxxxx
RAZORPAY_WEBHOOK_SECRET=xxxxxxxxxxxxxxxx
RAZORPAY_BASE_URL=https://api.razorpay.com/v1
```

**Important:**
- Never commit API secrets to Git.
- Never expose the Key Secret in frontend or mobile applications.
- Store credentials in environment variables or a secure secrets manager.
- Ensure staging and production credentials are separate.
- Do not use Live Mode credentials during testing.

Razorpay Dashboard: https://dashboard.razorpay.com/

## 3. API Integration Flow

The expected payment flow is:

1. Customer initiates a payment.
2. Application backend creates an order in Razorpay.
3. Razorpay returns a Razorpay Order ID.
4. Application initiates Razorpay Checkout.
5. Customer completes or cancels the payment.
6. Razorpay returns payment details.
7. Backend verifies the payment signature.
8. Backend validates the authoritative payment status.
9. Application updates its internal order/payment status.
10. Razorpay sends webhook notifications.
11. Application processes webhook events idempotently.

## 4. Test Scenarios

### 4.1 API Authentication

| Test Case | Expected Result |
|---|---|
| Valid Test Mode credentials | API authentication succeeds |
| Invalid Key ID | Authentication fails |
| Invalid Key Secret | Authentication fails |
| Missing credentials | Request is rejected |
| Live credentials against test configuration | Configuration mismatch is detected |

### 4.2 Create Razorpay Order

**API:** `POST /v1/orders`

Sample request:

```json
{
  "amount": 50000,
  "currency": "INR",
  "receipt": "test_receipt_001",
  "notes": {
    "environment": "staging",
    "purpose": "payment_testing"
  }
}
```

Expected response:

- HTTP success response.
- Razorpay Order ID is generated.
- Amount matches the requested amount.
- Currency is INR.
- Order ID is saved in the application database.
- Internal order is associated with the Razorpay Order ID.

Test cases:

| Test Case | Expected Result |
|---|---|
| Valid order request | Order created |
| Missing amount | Validation error |
| Zero amount | Request rejected |
| Negative amount | Request rejected |
| Missing currency | Validation error |
| Invalid currency | Request rejected |
| Duplicate receipt | Behaviour matches API requirements |
| Invalid authentication | Authentication error |

**Note:** Razorpay order amounts are specified in the smallest currency unit. For INR, ₹500 = 50000 paise.

### 4.3 Payment Checkout

Test the following payment scenarios using Razorpay Test Mode.

| Test Case | Expected Result |
|---|---|
| Successful card payment | Payment succeeds |
| Failed card payment | Payment failure handled |
| Successful UPI payment | Payment succeeds |
| Failed UPI payment | Payment failure handled |
| Customer cancels checkout | Payment remains unconfirmed |
| Customer closes browser | No false payment success |
| Network interruption | Payment state can be reconciled |
| Multiple payment attempts | No duplicate order fulfilment |

### 4.4 Payment Signature Verification

After successful Checkout, Razorpay returns:

```json
{
  "razorpay_payment_id": "pay_test_xxxxx",
  "razorpay_order_id": "order_test_xxxxx",
  "razorpay_signature": "signature_value"
}
```

Backend must verify the payment signature using HMAC SHA256.

Signature input:

```text
order_id + "|" + razorpay_payment_id
```

Use:
- The original order ID stored in the backend.
- The payment ID received from Checkout.
- The Razorpay Key Secret stored securely on the backend.

Test cases:

| Test Case | Expected Result |
|---|---|
| Valid signature | Verification succeeds |
| Invalid signature | Verification fails |
| Modified payment ID | Verification fails |
| Modified order ID | Verification fails |
| Missing signature | Request rejected |
| Signature from another order | Verification fails |

**Critical:** Never trust the frontend success response alone. Payment confirmation must be validated on the backend.

### 4.5 Fetch Payment Details

**API:** `GET /v1/payments/{payment_id}`

Validate the following fields:

- Payment ID
- Order ID
- Amount
- Currency
- Payment method
- Payment status
- Captured status
- Refund status

Test cases:

| Test Case | Expected Result |
|---|---|
| Valid payment ID | Payment details returned |
| Invalid payment ID | Appropriate error |
| Non-existent payment ID | Not found/error response |
| Valid authorized payment | Status correctly identified |
| Captured payment | Captured status identified |
| Failed payment | Failure status identified |

### 4.6 Webhook Testing

Configure a Test Mode webhook endpoint in the Razorpay Dashboard.

**Webhook URL:**

```text
https://staging.example.com/api/webhooks/razorpay
```

Subscribe to relevant events:

- `payment.authorized`
- `payment.captured`
- `payment.failed`
- `order.paid`
- `refund.created`
- `refund.processed`
- `refund.failed`

Validate:

| Test Case | Expected Result |
|---|---|
| Valid webhook | Event accepted |
| Invalid webhook signature | Request rejected |
| Missing signature header | Request rejected |
| Duplicate webhook | Event processed only once |
| Unknown event | Safely ignored or logged |
| Delayed webhook | Payment state reconciled |
| Webhook delivery failure | Retry handled |
| Out-of-order events | No invalid state transition |

Webhook security requirements:

- Verify the `X-Razorpay-Signature` header.
- Use the configured webhook secret.
- Validate against the original raw request body.
- Maintain event IDs for duplicate detection.
- Use `x-razorpay-event-id` for event deduplication.
- Return an appropriate 2xx response after durable event acceptance.
- Do not execute payment fulfilment multiple times.

### 4.7 Refund Testing

**API:** `POST /v1/payments/{payment_id}/refund`

Test scenarios:

| Test Case | Expected Result |
|---|---|
| Full refund | Refund initiated successfully |
| Partial refund | Requested partial amount processed |
| Invalid payment ID | Appropriate error |
| Refund amount greater than eligible amount | Request rejected |
| Refund on unsupported payment state | Appropriate error |
| Duplicate refund request | No unintended duplicate refund |
| Refund webhook | Internal refund status updated |
| Failed refund | Failure recorded correctly |

Validate the following:

- Refund ID
- Payment ID
- Refund amount
- Refund status
- Internal transaction status
- Refund webhook event

## 5. Application Database Validation

Verify that the application stores the correct information.

Suggested payment record fields:

| Field | Description |
|---|---|
| id | Internal payment ID |
| user_id | Customer identifier |
| order_id | Internal order ID |
| razorpay_order_id | Razorpay Order ID |
| razorpay_payment_id | Razorpay Payment ID |
| amount | Payment amount |
| currency | Payment currency |
| payment_status | Current payment status |
| payment_method | Payment method |
| signature_verified | Signature verification result |
| created_at | Creation timestamp |
| updated_at | Last updated timestamp |

Verify:

- No duplicate payment records.
- No payment is marked successful without verification.
- Payment amount matches the original order amount.
- Payment status is updated correctly.
- Refunds do not overwrite the original payment history.
- Webhook processing is idempotent.

## 6. Negative and Edge Case Testing

| Scenario | Expected Behaviour |
|---|---|
| Razorpay API timeout | Graceful failure/reconciliation |
| Backend unavailable | No incorrect payment confirmation |
| Customer closes checkout | No false success |
| Duplicate payment callback | No duplicate fulfilment |
| Duplicate webhook | Process only once |
| Invalid signature | Reject payment confirmation |
| Amount mismatch | Reject confirmation |
| Currency mismatch | Reject confirmation |
| Payment already processed | Prevent duplicate processing |
| Database failure | Recover without losing payment state |
| Webhook received before frontend callback | Correct payment state |
| Frontend callback received before webhook | Correct payment state |

## 7. Security Checklist

- [ ] Key Secret is never exposed to frontend.
- [ ] Credentials are stored securely.
- [ ] All payment APIs use HTTPS.
- [ ] Payment signature verification happens on the backend.
- [ ] Webhook signatures are verified.
- [ ] Raw webhook payload is used for signature validation.
- [ ] Duplicate events are handled safely.
- [ ] Amount and currency are validated server-side.
- [ ] Payment IDs are validated against internal orders.
- [ ] Sensitive credentials are removed from application logs.
- [ ] Test and Live Mode credentials are separated.

## 8. Test Execution Checklist

### Functional Testing

- [ ] Razorpay authentication
- [ ] Create order API
- [ ] Checkout initialization
- [ ] Successful payment
- [ ] Failed payment
- [ ] Cancelled payment
- [ ] Payment signature verification
- [ ] Fetch payment API
- [ ] Payment status update
- [ ] Webhook processing
- [ ] Refund processing

### Integration Testing

- [ ] Backend and Razorpay communication
- [ ] Frontend and backend payment communication
- [ ] Database persistence
- [ ] Webhook endpoint connectivity
- [ ] Duplicate event handling
- [ ] Payment reconciliation
- [ ] Error handling and logging

### Regression Testing

- [ ] Existing order flow unaffected
- [ ] Existing user checkout unaffected
- [ ] No duplicate transactions
- [ ] No incorrect payment status updates
- [ ] No unexpected changes to existing APIs

## 9. Expected Payment State Transitions

The application should support valid payment lifecycle transitions.

```text
CREATED
   |
   v
PENDING
   |
   +----> AUTHORIZED
   |          |
   |          v
   |       CAPTURED
   |          |
   |          v
   |       REFUNDED
   |
   +----> FAILED
   |
   +----> CANCELLED
```

Note: This is an illustrative application-level state flow. Implement actual transitions according to Razorpay payment statuses, capture configuration, and refund lifecycle. Do not assume every payment follows every state.

## 10. Production Readiness Criteria

The integration is ready for production only when:

1. All critical functional test cases pass.
2. Successful and failed payments are handled correctly.
3. Backend signature verification works.
4. Webhook signature validation works.
5. Duplicate webhook events are handled idempotently.
6. Payment status reconciliation is implemented.
7. Refund scenarios have been tested.
8. No secrets are exposed in frontend code or logs.
9. Test and Live Mode configurations are separated.
10. QA and development teams approve the integration.

## 11. Test Execution Report

| Item | Details |
|---|---|
| Application Version | TBD |
| API Version | TBD |
| Environment | Staging |
| Razorpay Mode | Test |
| Executed By | TBD |
| Execution Date | TBD |
| Total Test Cases | TBD |
| Passed | TBD |
| Failed | TBD |
| Blocked | TBD |
| Overall Status | Pending |

### Defect Tracking

For each failed test, record:

- Test Case ID
- API Endpoint
- Request Payload
- Response Payload
- Expected Result
- Actual Result
- Error Message
- Severity
- Defect ID
- Resolution Status

## 12. Official Razorpay Documentation

1. Razorpay API Documentation: https://razorpay.com/docs/api/
2. Payment Gateway Integration: https://razorpay.com/docs/payments/payment-gateway/
3. Orders API: https://razorpay.com/docs/api/orders/
4. Payments API: https://razorpay.com/docs/api/payments/
5. Payment Signature Verification: https://razorpay.com/docs/payments/payment-gateway/quick-integration/
6. Webhooks: https://razorpay.com/docs/webhooks/
7. Refunds API: https://razorpay.com/docs/api/refunds/
8. Razorpay Dashboard: https://dashboard.razorpay.com/

---

## Final Sign-off

| Role | Name | Status | Date |
|---|---|---|---|
| Developer | TBD | Pending | TBD |
| QA Engineer | TBD | Pending | TBD |
| Tech Lead | TBD | Pending | TBD |
| Product Owner | TBD | Pending | TBD |

**Document End**
