from datetime import datetime, timezone

def event(event_type: str, negotiation_id: str, details: dict) -> dict:
    return {"timestamp": datetime.now(timezone.utc).isoformat(),
            "negotiation_id": negotiation_id, "event": event_type, "details": details}
