"""Turn a private JUnit XML report into results that are safe to show an implementer.

Prints, per test: an opaque ID, the outcome, a broad failure category and the
last operation as METHOD + route. Never prints test names, assertion text,
expected values, request bodies or tracebacks.
"""
import hashlib
import hmac
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

CONNECTION = ("ConnectError", "ConnectTimeout", "RemoteProtocolError", "ReadError")
TIMEOUT = ("ReadTimeout", "WriteTimeout", "PoolTimeout", "TimeoutException")


def opaque(secret, system, test_id):
    return "T" + hmac.new(secret, f"{system}:{test_id}".encode(), hashlib.sha256).hexdigest()[:8]


def category(problem, props):
    kind = (problem.get("type") or "") + " " + (problem.get("message") or "")[:200]
    if any(name in kind for name in CONNECTION):
        return "connection_error"
    if any(name in kind for name in TIMEOUT):
        return "timeout"
    status = props.get("status", "")
    if status.startswith("5"):
        return "server_error"
    return "behaviour_mismatch"


def main(system, report, secret_file):
    secret = Path(secret_file).read_bytes().strip()
    root = ET.parse(report).getroot()
    rows, counts = [], {"passed": 0, "failed": 0, "skipped": 0}
    for case in root.iter("testcase"):
        test_id = f"{case.get('classname')}::{case.get('name')}"
        props = {p.get("name"): p.get("value") for p in case.iter("property")}
        problem = case.find("failure")
        if problem is None:
            problem = case.find("error")
        if case.find("skipped") is not None:
            outcome, cat = "skipped", ""
        elif problem is not None:
            outcome, cat = "failed", category(problem, props)
        else:
            outcome, cat = "passed", ""
        counts[outcome] += 1
        rows.append((opaque(secret, system, test_id), outcome, cat, props.get("op", "") if cat else ""))

    rows.sort()
    print(f"system {system}: {counts['passed']} passed, {counts['failed']} failed, {counts['skipped']} skipped")
    for row in rows:
        if row[1] != "passed":
            print("  ".join(x for x in row if x))
    return 0 if counts["failed"] == 0 and counts["passed"] > 0 else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
