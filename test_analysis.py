from core.analysis import evaluate_rules


def test_midnight_loitering_triggers_alert():
    telemetry = {"timestamp": "2026-12-02T00:01:00+05:30", "altitude": 20}
    frame = {"description": "Person loitering near main gate"}
    result = evaluate_rules(telemetry, frame)
    assert result["is_alert"] is True
    assert any(a["category"] == "suspicious_activity" for a in result["alerts"])
    assert any(a["category"] == "after_hours_activity" for a in result["alerts"])


def test_low_altitude_alert():
    result = evaluate_rules({"timestamp": "2026-12-02T14:00:00+05:30", "altitude": 4.5},
                            {"description": "Clear sky"})
    assert result["is_alert"] is True
    assert result["severity"] == "critical"


def test_normal_daytime_event_no_alert():
    result = evaluate_rules({"timestamp": "2026-12-02T14:00:00+05:30", "altitude": 20},
                            {"description": "Blue Ford truck at garage"})
    assert result["is_alert"] is False
    assert result["alerts"] == []
