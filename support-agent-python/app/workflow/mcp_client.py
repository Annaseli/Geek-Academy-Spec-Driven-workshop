import json
import logging

from app.models import CustomerRecord

logger = logging.getLogger(__name__)

MCP_URL = "http://localhost:5058/mcp"


async def lookup_customer(email: str) -> CustomerRecord | None:
    """Call the MCP lookup_customer tool. Returns None if MCP is unavailable or customer not found."""
    try:
        from mcp.client.streamable_http import streamablehttp_client
        from mcp.client.session import ClientSession

        async with streamablehttp_client(url=MCP_URL) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool("lookup_customer", arguments={"email": email})

                if not result.content:
                    return None

                text = result.content[0].text
                data = json.loads(text)

                if "error" in data:
                    logger.info("Customer not found in MCP: %s", email)
                    return None

                return CustomerRecord(
                    email=data["customer_email"],
                    name=data["customer_name"],
                    plan=data["plan"],
                    signup_date=data["signup_date"],
                    last_charge_amount=data["last_charge_amount"],
                    last_charge_date=data["last_charge_date"],
                    refunds_last_12_months=data["refunds_last_12_months"],
                    contacts_last_30_days=data["contacts_last_30_days"],
                    account_status=data["account_status"],
                )
    except Exception as exc:
        logger.warning("MCP lookup_customer failed (falling back to Lab 1): %s", exc)
        return None


async def create_ticket(ticket_type: str, customer_email: str, details: str) -> str | None:
    """Call the MCP create_ticket tool. Returns ticket ID or None if MCP is unavailable."""
    try:
        from mcp.client.streamable_http import streamablehttp_client
        from mcp.client.session import ClientSession

        async with streamablehttp_client(url=MCP_URL) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool("create_ticket", arguments={
                    "ticket_type": ticket_type,
                    "customer_email": customer_email,
                    "details": details,
                })

                if not result.content:
                    return None

                text = result.content[0].text
                data = json.loads(text)
                return data.get("id")
    except Exception as exc:
        logger.warning("MCP create_ticket failed (falling back to mock): %s", exc)
        return None