from app.fake_db import TRANSACTIONS


class ToolError(Exception):
    pass


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_transaction",
            "description": (
                "Fetch one payment transaction by its gateway payment ID (e.g. pay_001). "
                "Returns status, amount, currency, error_reason and timestamp. "
                "Only returns transactions belonging to the current tenant."
            ),
            "parameters": {
                "type": "object",
                "properties": {"transaction_id": {"type": "string", "description": "Gateway payment ID"}},
                "required": ["transaction_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_failed_payments",
            "description": (
                "List failed payments for the current tenant on a given date (YYYY-MM-DD). "
                "Use this for questions about failure counts, trends or common failure reasons."
            ),
            "parameters": {
                "type": "object",
                "properties": {"date": {"type": "string", "description": "Date in YYYY-MM-DD"}},
                "required": ["date"],
            },
        },
    },
]


def execute_tool(name: str, args: dict, tenant_id: str) -> dict | list:
    # tenant_id comes from OUR auth layer, never from the model's arguments.
    if name == "get_transaction":
        txn = TRANSACTIONS.get(str(args.get("transaction_id", "")))
        if txn is None or txn["tenant_id"] != tenant_id:
            raise ToolError(f"No transaction {args.get('transaction_id')} found for this tenant.")
        return {"transaction_id": args["transaction_id"], **txn}
    if name == "list_failed_payments":
        date = str(args.get("date", ""))
        return [
            {"transaction_id": tid, "amount": t["amount"], "error_reason": t["error_reason"]}
            for tid, t in TRANSACTIONS.items()
            if t["tenant_id"] == tenant_id and t["status"] == "failed" and t["created_at"].startswith(date)
        ]
    raise ToolError(f"Unknown tool {name}")
