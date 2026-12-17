TRANSACTIONS = {
    "pay_001": {"tenant_id": "t_acme", "gateway": "razorpay", "amount": 499.0, "currency": "INR",
                "status": "failed", "error_reason": "card_declined", "created_at": "2026-12-10T10:15:00Z"},
    "pay_002": {"tenant_id": "t_acme", "gateway": "razorpay", "amount": 1299.0, "currency": "INR",
                "status": "captured", "error_reason": None, "created_at": "2026-12-10T11:02:00Z"},
    "pay_003": {"tenant_id": "t_acme", "gateway": "razorpay", "amount": 250.0, "currency": "INR",
                "status": "failed", "error_reason": "insufficient_funds", "created_at": "2026-12-10T13:40:00Z"},
    "pay_004": {"tenant_id": "t_acme", "gateway": "razorpay", "amount": 999.0, "currency": "INR",
                "status": "failed", "error_reason": "card_declined", "created_at": "2026-12-10T18:05:00Z"},
    "pay_005": {"tenant_id": "t_globex", "gateway": "stripe", "amount": 45.0, "currency": "USD",
                "status": "failed", "error_reason": "authentication_required", "created_at": "2026-12-10T09:00:00Z"},
}
