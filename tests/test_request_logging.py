import json


def test_requests_have_distinct_ids_and_safe_log_fields(client, caplog):
    ids = set()
    for path, route, status in [
        ("/health?token=private", "/health", 200),
        ("/private/missing", "<unmatched>", 404),
    ]:
        response = client.get(path, headers={"Authorization": "Bearer private"})
        record = next(r for r in reversed(caplog.records) if r.name.endswith(".requests"))
        message = record.getMessage()
        entry = json.loads(message)
        assert "private" not in message
        assert entry["method"] == "GET"
        assert entry["route"] == route
        assert entry["status"] == response.status_code == status
        assert entry["duration_ms"] >= 0
        assert entry["request_id"] == response.headers["X-Request-ID"]
        ids.add(entry["request_id"])
    assert len(ids) == 2
