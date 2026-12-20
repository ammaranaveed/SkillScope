"""Smoke-test a running SkillScope API (on this computer or online). Standard library only.

    python scripts/check_deploy.py
    python scripts/check_deploy.py --url https://YOUR-API.onrender.com
    python scripts/check_deploy.py --url https://YOUR-API.onrender.com --origin https://YOUR-APP.vercel.app

A free online server may need about a minute to wake up: the first call waits for it.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request


def call(method: str, url: str, body: dict | None = None, headers: dict | None = None, timeout: int = 100):
    """Return (status, parsed JSON or text, lower-cased response headers)."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    request = urllib.request.Request(url, data=data, method=method)
    request.add_header("Accept", "application/json")
    if data is not None:
        request.add_header("Content-Type", "application/json")
    for key, value in (headers or {}).items():
        request.add_header(key, value)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status, raw, response_headers = response.status, response.read(), response.headers
    except urllib.error.HTTPError as error:
        status, raw, response_headers = error.code, error.read(), error.headers
    text = raw.decode("utf-8", "replace")
    try:
        payload = json.loads(text) if text else None
    except ValueError:
        payload = text
    return status, payload, {key.lower(): value for key, value in response_headers.items()}


def wait_until_awake(base: str, attempts: int = 9) -> bool:
    for attempt in range(1, attempts + 1):
        try:
            status, payload, _ = call("GET", f"{base}/api/health")
            if status == 200 and isinstance(payload, dict):
                return True
            print(f"  health answered HTTP {status}, waiting..." + ("  (401 means this address is protected: use the production address)" if status == 401 else ""))
        except (urllib.error.URLError, OSError, TimeoutError) as error:
            print(f"  not reachable yet ({type(error).__name__}), attempt {attempt}/{attempts}")
        time.sleep(10)
    return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--origin", default=None, help="the website address, to check CORS")
    args = parser.parse_args()
    base = args.url.rstrip("/")

    print(f"Checking {base}")
    if not wait_until_awake(base):
        print("FAIL the API did not answer. Is it running (or still waking up)?")
        return 1

    def fetch(path: str):
        status, payload, _ = call("GET", base + path)
        assert status == 200, f"HTTP {status}: {str(payload)[:120]}"
        return payload

    def health() -> str:
        data = fetch("/api/health")
        assert data["status"] == "ok", f"status is {data['status']}"
        assert data["jobs"], "the database has no jobs"
        assert all(data["models"].values()), f"models: {data['models']}"
        return f"{data['jobs']:,} jobs, both models present, v{data['version']}"

    def jobs() -> str:
        data = fetch("/api/jobs?limit=3")
        assert data["total"] > 0 and data["items"], "no jobs returned"
        assert all(item["url"].startswith("http") for item in data["items"]), "a job has no source link"
        return f"{data['total']:,} jobs, every card links to {data['items'][0]['source_name']}"

    def overview() -> str:
        data = fetch("/api/analytics/overview")
        assert data["live"]["total_jobs"] > 0, "no live jobs"
        assert data["historical"] is not None, "historical_summary.json is missing"
        return f"{data['live']['total_jobs']:,} live jobs, {data['historical']['totals']['rows']:,} historical"

    def skills() -> str:
        data = fetch("/api/analytics/skills")
        assert data["historical"]["top_skills"], "no top skills"
        return f"top skill: {data['historical']['top_skills'][0]['skill']}"

    def trends() -> str:
        data = fetch("/api/analytics/trends")
        assert data["monthly_skill_share"], "no monthly trends"
        return f"{len(data['monthly_skill_share'])} skills over {len(data['monthly_postings'])} months"

    def models() -> str:
        data = fetch("/api/models")
        assert len(data["models"]) == 2 and all(m["available"] for m in data["models"]), "a model is missing"
        return ", ".join(f"{m['track']} f1={m['test_metrics']['macro_f1']}" for m in data["models"])

    def sync_status() -> str:
        data = fetch("/api/sync/status")
        assert data["sources"], "no sources"
        return f"{data['total_jobs']:,} jobs, {len(data['recent_runs'])} recent runs"

    def drift() -> str:
        data = fetch("/api/drift")
        assert set(data["drift"]["settings"]) >= {"A", "B", "C"}, "drift settings are incomplete"
        return f"rules {data['drift']['rules_version']}, sets A/B/C present"

    def predict() -> str:
        status, data, _ = call("POST", f"{base}/api/predict", {"job_title": "Data Analyst", "skills": ["sql", "excel", "tableau"]})
        assert status == 200, f"HTTP {status}: {str(data)[:120]}"
        assert len(data["skills_only"]["predictions"]) == 3 and len(data["title_skills"]["predictions"]) == 3, "need 3 suggestions each"
        return f"skills_only -> {data['skills_only']['predictions'][0]['label']}, title_skills -> {data['title_skills']['predictions'][0]['label']}"

    def cors() -> str:
        status, _, headers = call(
            "OPTIONS", f"{base}/api/predict",
            headers={"Origin": args.origin, "Access-Control-Request-Method": "POST"},
        )
        allowed = headers.get("access-control-allow-origin")
        assert allowed == args.origin, f"the API answered '{allowed}' for origin {args.origin}"
        return f"{args.origin} is allowed"

    checks = [
        ("health", health), ("jobs", jobs), ("analytics overview", overview), ("analytics skills", skills),
        ("analytics trends", trends), ("models", models), ("sync status", sync_status),
        ("drift", drift), ("predict", predict),
    ]
    if args.origin:
        checks.append(("cors", cors))

    failures = 0
    for name, check in checks:
        started = time.time()
        try:
            detail, mark = check(), "OK  "
        except AssertionError as error:
            detail, mark, failures = str(error) or "assertion failed", "FAIL", failures + 1
        except Exception as error:  # noqa: BLE001 - report any problem as a failed check
            detail, mark, failures = f"{type(error).__name__}: {error}", "FAIL", failures + 1
        print(f"{mark} {name:<20} {detail} ({time.time() - started:.1f}s)")

    print(f"\n{len(checks) - failures} of {len(checks)} checks passed.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())