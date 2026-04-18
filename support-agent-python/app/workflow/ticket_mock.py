import uuid

from app.console_ui import COLOR_GRAY, write_colored_line


def create_mock_ticket(ticket_type: str, details: str) -> str:
    ticket_id = f"MOCK-{uuid.uuid4().hex[:8].upper()}"
    write_colored_line(f"  [Mock] Created {ticket_type} ticket {ticket_id}: {details}", COLOR_GRAY)
    return ticket_id