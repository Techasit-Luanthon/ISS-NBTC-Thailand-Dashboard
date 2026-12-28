import requests

from modules import github_security


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            error = requests.HTTPError(f"HTTP {self.status_code}")
            error.response = self
            raise error

    def json(self):
        return self.payload


def test_load_open_security_alerts_fetches_all_categories(monkeypatch):
    requested = []
    payloads = {
        "code-scanning": [
            {
                "number": 7,
                "rule": {
                    "id": "unsafe-call",
                    "description": "Unsafe call",
                    "security_severity_level": "high",
                },
                "most_recent_instance": {
                    "location": {"path": "src/app.py", "start_line": 12}
                },
                "html_url": "https://github.com/example/repo/security/code-scanning/7",
            }
        ],
        "secret-scanning": [],
        "dependabot": [],
    }

    def fake_get(url, *, headers, params, timeout):
        requested.append((url, headers, params, timeout))
        category = next(name for name in payloads if name in url)
        return FakeResponse(payloads[category])

    monkeypatch.setattr(github_security.requests, "get", fake_get)

    findings, errors = github_security.load_open_security_alerts(
        "local-token", "example/repo"
    )

    assert errors == {}
    assert len(requested) == 3
    assert all(call[1]["Authorization"] == "Bearer local-token" for call in requested)
    assert all(
        call[2] == {"state": "open", "per_page": 100, "page": 1}
        for call in requested
    )
    assert findings == [
        {
            "Source": "Code scanning",
            "Alert": "Unsafe call",
            "Severity": "high",
            "Location": "src/app.py:12",
            "Created": "",
            "Alert URL": "https://github.com/example/repo/security/code-scanning/7",
            "ID": "Code scanning:7",
        }
    ]


def test_load_open_security_alerts_reports_category_http_errors(monkeypatch):
    def fake_get(url, **kwargs):
        if "secret-scanning" in url:
            return FakeResponse([], status_code=403)
        return FakeResponse([])

    monkeypatch.setattr(github_security.requests, "get", fake_get)

    findings, errors = github_security.load_open_security_alerts(
        "local-token", "example/repo"
    )

    assert findings == []
    assert errors == {"Secret scanning": "GitHub API returned HTTP 403."}


def test_load_open_security_alerts_requires_token():
    import pytest

    with pytest.raises(
        ValueError, match="A GitHub token is required to read security alerts."
    ):
        github_security.load_open_security_alerts("")


def test_load_open_security_alerts_reports_page_limit(monkeypatch):
    monkeypatch.setattr(github_security, "MAX_ALERT_PAGES", 1)

    def fake_get(url, **kwargs):
        if "code-scanning" in url:
            return FakeResponse([{"number": number} for number in range(100)])
        return FakeResponse([])

    monkeypatch.setattr(github_security.requests, "get", fake_get)

    findings, errors = github_security.load_open_security_alerts(
        "local-token", "example/repo"
    )

    assert len(findings) == 100
    assert errors == {
        "Code scanning": (
            "Reached the 100-alert limit; additional findings may be omitted."
        )
    }
