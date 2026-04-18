import json
import pathlib
from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP

# Load customer data at startup
_DATA_PATH = pathlib.Path(__file__).parent / "data" / "mock_customers.json"
_raw = json.loads(_DATA_PATH.read_text(encoding="utf-8"))
_customers: dict[str, dict] = {c["customer_email"]: c for c in _raw}

# In-memory ticket store
_tickets: list[dict] = []
_ticket_counter = 0

mcp = FastMCP(
    "SupportOps",
    host="127.0.0.1",
    port=5058,
    stateless_http=True,
)


@mcp.tool()
def lookup_customer(email: str) -> dict:
    """Look up a customer by email address. Returns the customer record or an error if not found."""
    customer = _customers.get(email)
    if customer is None:
        return {"error": "not_found", "message": f"No customer found with email: {email}"}
    return customer


@mcp.tool()
def create_ticket(ticket_type: str, customer_email: str, details: str) -> dict:
    """Create a support ticket (refund, cancellation, or escalation). Returns the created ticket with ID."""
    global _ticket_counter
    _ticket_counter += 1
    ticket_id = f"TKT-{_ticket_counter:04d}"

    ticket = {
        "id": ticket_id,
        "ticket_type": ticket_type,
        "customer_email": customer_email,
        "details": details,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    _tickets.append(ticket)
    return ticket


@mcp.tool()
def list_tickets() -> list[dict]:
    """List all support tickets created during this session."""
    return _tickets


if __name__ == "__main__":
    mcp.run(transport="streamable-http")