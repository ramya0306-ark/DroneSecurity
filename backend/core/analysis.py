"""Rule-first security analysis with optional LLM enrichment."""
from datetime import datetime


def evaluate_rules(telemetry: dict, frame: dict) -> dict:
    description = str(frame.get("description", "")).lower()
    timestamp = str(telemetry.get("timestamp", frame.get("timestamp", "")))
    try:
        hour = datetime.fromisoformat(timestamp.replace("Z", "+00:00")).hour
    except (ValueError, TypeError):
        hour = None
    alerts = []
    if any(term in description for term in ("loiter", "attempting to open", "intruder", "unauthorized")):
        alerts.append({"category": "suspicious_activity", "severity": "high",
                       "reason": "Frame description indicates potentially suspicious activity."})
    if "gate" in description and hour is not None and (hour >= 22 or hour < 5) and "no activity" not in description:
        alerts.append({"category": "after_hours_activity", "severity": "medium",
                       "reason": "Activity detected near the gate during restricted hours."})
    try:
        altitude = float(telemetry.get("altitude", 999))
    except (TypeError, ValueError):
        altitude = 999
    if altitude < 5:
        alerts.append({"category": "drone_safety", "severity": "critical",
                      "reason": f"Drone altitude is {altitude:g} m, below the 5 m safety threshold."})
    return {"is_alert": bool(alerts), "alerts": alerts,
            "severity": max((a["severity"] for a in alerts),
                            key={"low": 0, "medium": 1, "high": 2, "critical": 3}.get, default="low")}
