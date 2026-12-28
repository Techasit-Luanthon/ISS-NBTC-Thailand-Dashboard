import os
from urllib.parse import quote

import requests

GITHUB_REPOSITORY = "Techasit-Luanthon/ISS-NBTC-Thailand-Dashboard"
GITHUB_API_URL = "https://api.github.com"
GITHUB_API_TIMEOUT_SECONDS = 12
GITHUB_API_HEADERS = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}
MAX_ALERT_PAGES = 10
ALERT_ENDPOINTS = {
    "Code scanning": "code-scanning/alerts",
    "Secret scanning": "secret-scanning/alerts",
    "Dependabot": "dependabot/alerts",
}


def _format_alert(source, alert):
    number = alert.get("number", "unknown")
    severity = "unknown"
    title = f"{source} alert #{number}"
    location = ""

    if source == "Code scanning":
        rule = alert.get("rule") or {}
        instance = alert.get("most_recent_instance") or {}
        severity = (
            rule.get("security_severity_level") or rule.get("severity") or "unknown"
        )
        title = rule.get("description") or rule.get("id") or title
        location_data = instance.get("location") or {}
        location = location_data.get("path") or ""
        if location and location_data.get("start_line"):
            location += f":{location_data['start_line']}"
    elif source == "Secret scanning":
        title = (
            alert.get("secret_type_display_name")
            or alert.get("secret_type")
            or title
        )
        location_data = alert.get("secret_location") or {}
        location = location_data.get("path") or ""
    else:
        dependency = alert.get("dependency") or {}
        package = dependency.get("package") or {}
        advisory = alert.get("security_advisory") or {}
        title = advisory.get("summary") or package.get("name") or title
        severity = advisory.get("severity") or "unknown"
        location = dependency.get("manifest_path") or ""

    return {
        "Source": source,
        "Alert": title,
        "Severity": str(severity).lower(),
        "Location": location,
        "Created": alert.get("created_at") or "",
        "Alert URL": alert.get("html_url") or "",
        "ID": f"{source}:{number}",
    }


def _fetch_open_alerts(token, source, endpoint, owner, repository):
    url = (
        f"{GITHUB_API_URL}/repos/{quote(owner, safe='')}/"
        f"{quote(repository, safe='')}/{endpoint}"
    )
    headers = {
        **GITHUB_API_HEADERS,
        "Authorization": f"Bearer {token}",
    }
    results = []

    for page in range(1, MAX_ALERT_PAGES + 1):
        response = requests.get(
            url,
            headers=headers,
            params={"state": "open", "per_page": 100, "page": page},
            timeout=GITHUB_API_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, list):
            raise ValueError(f"{source} API response must be a list.")
        results.extend(_format_alert(source, item) for item in payload)
        if len(payload) < 100:
            break

    truncated = page == MAX_ALERT_PAGES and len(payload) == 100
    return results, truncated


def load_open_security_alerts(token, repository=GITHUB_REPOSITORY):
    """Fetch open GitHub Advanced Security findings without treating them as incidents."""
    if not token:
        raise ValueError("A GitHub token is required to read security alerts.")
    if "/" not in repository:
        raise ValueError("Repository must use the owner/name format.")

    owner, name = repository.split("/", 1)
    findings = []
    errors = {}
    for source, endpoint in ALERT_ENDPOINTS.items():
        try:
            category_findings, truncated = _fetch_open_alerts(
                token, source, endpoint, owner, name
            )
            findings.extend(category_findings)
            if truncated:
                errors[source] = (
                    f"Reached the {MAX_ALERT_PAGES * 100}-alert limit; "
                    "additional findings may be omitted."
                )
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else "unknown"
            errors[source] = f"GitHub API returned HTTP {status}."
        except (requests.RequestException, ValueError) as exc:
            errors[source] = str(exc)

    return findings, errors


def get_github_token():
    """Read the optional local GitHub token from the process environment."""
    return os.environ.get("GITHUB_TOKEN", "").strip()
