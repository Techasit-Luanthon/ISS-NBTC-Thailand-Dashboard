from datetime import timezone

import pandas as pd
import pytest

from modules import nbtc_data


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def api_payload(records):
    return {"success": True, "result": {"records": records}}


def test_load_nbtc_api_data_uses_public_resource_and_sorts_quarters(monkeypatch):
    calls = {}
    payload = api_payload(
        [
            {"YEAR": 2026, "QUARTER": 3, "VALUE": "35.81"},
            {"YEAR": 2026, "QUARTER": 1, "VALUE": 35.2},
        ]
    )

    def fake_get(url, *, params, timeout):
        calls.update(url=url, params=params, timeout=timeout)
        return FakeResponse(payload)

    monkeypatch.setattr(nbtc_data.requests, "get", fake_get)
    nbtc_data.load_nbtc_api_data.clear()

    data, retrieved_at = nbtc_data.load_nbtc_api_data()

    assert calls["url"] == nbtc_data.NBTC_DATASTORE_API_URL
    assert calls["params"]["resource_id"] == nbtc_data.NBTC_RESOURCE_ID
    assert calls["timeout"] == nbtc_data.NBTC_TIMEOUT_SECONDS
    assert data["Period"].tolist() == ["2026 Q1", "2026 Q3"]
    assert data["Penetration (%)"].tolist() == [35.2, 35.81]
    assert retrieved_at.tzinfo == timezone.utc


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ({"success": False, "error": {"message": "resource unavailable"}}, "resource unavailable"),
        (api_payload([{"YEAR": 2026, "QUARTER": 1}]), "missing required fields: VALUE"),
        (
            api_payload([{"YEAR": 2026, "QUARTER": 5, "VALUE": 30}]),
            "QUARTER",
        ),
        (
            api_payload([{"YEAR": "not-a-year", "QUARTER": 1, "VALUE": 30}]),
            "YEAR",
        ),
        (
            api_payload([{"YEAR": 2026, "QUARTER": 1, "VALUE": 101}]),
            "percentages from 0 to 100",
        ),
    ],
)
def test_parse_nbtc_response_rejects_invalid_api_data(payload, message):
    with pytest.raises(ValueError, match=message):
        nbtc_data._parse_nbtc_response(payload)


def test_parse_nbtc_response_rejects_empty_records():
    with pytest.raises(ValueError, match="contains no dataset records"):
        nbtc_data._parse_nbtc_response(api_payload([]))


def test_csv_validator_remains_independent():
    frame = pd.DataFrame(
        {
            "date": ["2026-01-01"],
            "topic": ["sample"],
            "value": [1],
            "unit": ["count"],
            "source_url": ["https://example.com"],
        }
    )

    valid, message = nbtc_data.validate_nbtc_csv(frame)

    assert valid is True
    assert message == "CSV structure is valid."
