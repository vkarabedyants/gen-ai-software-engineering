"""Generate deterministic sample fixtures for the homework.

Run once to regenerate:
    python fixtures/generate.py

Produces:
    fixtures/sample_tickets.csv   (50 tickets)
    fixtures/sample_tickets.json  (20 tickets)
    fixtures/sample_tickets.xml   (30 tickets)
    fixtures/invalid_tickets.csv  (rows that fail validation)
    fixtures/invalid_tickets.json (malformed + invalid)
    fixtures/invalid_tickets.xml  (invalid)
    fixtures/malformed.csv        (broken file)
    fixtures/malformed.json       (broken file)
    fixtures/malformed.xml        (broken file)
"""
from __future__ import annotations

import csv
import json
import random
from pathlib import Path
from xml.etree import ElementTree as ET

random.seed(20260525)

HERE = Path(__file__).resolve().parent

CATEGORIES = ["account_access", "technical_issue", "billing_question",
              "feature_request", "bug_report", "other"]
PRIORITIES = ["urgent", "high", "medium", "low"]
STATUSES = ["new", "in_progress", "waiting_customer", "resolved", "closed"]
SOURCES = ["web_form", "email", "api", "chat", "phone"]
DEVICES = ["desktop", "mobile", "tablet"]

SUBJECTS_BY_CAT = {
    "account_access": [
        "Can't access my account",
        "Forgot password and 2FA",
        "Locked out after 2FA reset",
        "Login not working with SSO",
    ],
    "technical_issue": [
        "App crashes when opening dashboard",
        "Getting 500 error on save",
        "Timeout while loading reports",
        "Slow page load times",
    ],
    "billing_question": [
        "Unexpected charge on invoice",
        "Need a refund for last month",
        "Question about subscription pricing",
        "Where is my receipt?",
    ],
    "feature_request": [
        "Please add dark mode",
        "Feature request: export to PDF",
        "Suggestion: keyboard shortcuts",
        "Would like API for bulk delete",
    ],
    "bug_report": [
        "Bug: duplicate emails on signup",
        "Defect in date picker",
        "Steps to reproduce: search returns empty",
        "Bug report — settings not saved",
    ],
    "other": [
        "General question about your product",
        "How do I get started?",
        "Need help with onboarding",
    ],
}

DESCRIPTIONS_BY_CAT = {
    "account_access": [
        "I cannot access my account since this morning. Tried password reset twice.",
        "The 2FA code never arrives. Please help, this is blocking my work.",
    ],
    "technical_issue": [
        "Every time I open the dashboard the app crashes. Critical for production.",
        "Receiving HTTP 500 when I press save. The error started today.",
    ],
    "billing_question": [
        "I see a duplicate charge on my latest invoice. Could you please refund?",
        "Could you clarify the difference between the team and business plans?",
    ],
    "feature_request": [
        "It would be great to have a dark theme, especially for late-night work.",
        "Please consider adding keyboard shortcuts, suggestion from our team.",
    ],
    "bug_report": [
        "Steps to reproduce: open settings, change locale, save — value is not persisted.",
        "Bug: when I create a duplicate tag, the API returns 200 instead of 409.",
    ],
    "other": [
        "I just have a quick general question regarding your product roadmap.",
        "Looking for tips to onboard a new team of five engineers.",
    ],
}


def make_row(i: int, category: str) -> dict:
    return {
        "customer_id": f"cust-{1000 + i}",
        "customer_email": f"user{i}@example.com",
        "customer_name": f"User {i}",
        "subject": random.choice(SUBJECTS_BY_CAT[category]),
        "description": random.choice(DESCRIPTIONS_BY_CAT[category]),
        "category": category,
        "priority": random.choice(PRIORITIES),
        "status": random.choice(STATUSES),
        "assigned_to": random.choice(["", "agent-1", "agent-2", "agent-3"]),
        "tags": ",".join(random.sample(["paid", "vip", "trial", "enterprise", "free"], k=2)),
        "source": random.choice(SOURCES),
        "browser": random.choice(["Chrome 142", "Firefox 130", "Safari 18", ""]),
        "device_type": random.choice(DEVICES),
    }


def write_csv(rows: list[dict], path: Path) -> None:
    fields = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in rows:
            writer.writerow(r)


def write_json(rows: list[dict], path: Path) -> None:
    docs = []
    for r in rows:
        flat = {k: v for k, v in r.items() if k not in ("source", "browser", "device_type", "tags")}
        flat["tags"] = [t for t in r["tags"].split(",") if t]
        flat["metadata"] = {
            "source": r["source"],
            "browser": r["browser"] or None,
            "device_type": r["device_type"],
        }
        docs.append(flat)
    path.write_text(json.dumps(docs, indent=2, ensure_ascii=False), encoding="utf-8")


def write_xml(rows: list[dict], path: Path) -> None:
    root = ET.Element("tickets")
    for r in rows:
        t = ET.SubElement(root, "ticket")
        for key in ("customer_id", "customer_email", "customer_name", "subject",
                    "description", "category", "priority", "status", "assigned_to"):
            ET.SubElement(t, key).text = r[key] or ""
        tags_el = ET.SubElement(t, "tags")
        for tg in [x for x in r["tags"].split(",") if x]:
            ET.SubElement(tags_el, "tag").text = tg
        meta_el = ET.SubElement(t, "metadata")
        ET.SubElement(meta_el, "source").text = r["source"]
        if r["browser"]:
            ET.SubElement(meta_el, "browser").text = r["browser"]
        ET.SubElement(meta_el, "device_type").text = r["device_type"]
    ET.indent(root, space="  ")
    path.write_bytes(ET.tostring(root, encoding="utf-8", xml_declaration=True))


def main() -> None:
    csv_rows = [make_row(i, random.choice(CATEGORIES)) for i in range(50)]
    write_csv(csv_rows, HERE / "sample_tickets.csv")

    json_rows = [make_row(100 + i, random.choice(CATEGORIES)) for i in range(20)]
    write_json(json_rows, HERE / "sample_tickets.json")

    xml_rows = [make_row(200 + i, random.choice(CATEGORIES)) for i in range(30)]
    write_xml(xml_rows, HERE / "sample_tickets.xml")

    # Invalid data — fields that fail Pydantic but are well-formed structurally
    bad_csv_rows = [
        # bad email
        {**make_row(900, "other"), "customer_email": "not-an-email"},
        # subject empty
        {**make_row(901, "other"), "subject": ""},
        # description too short
        {**make_row(902, "other"), "description": "short"},
        # invalid category enum
        {**make_row(903, "other"), "category": "made_up_category"},
    ]
    write_csv(bad_csv_rows, HERE / "invalid_tickets.csv")

    bad_json = [
        {**csv_rows[0], "customer_email": "bad"},
        {**csv_rows[1], "subject": ""},
    ]
    # rewrite without unsupported flat fields the way write_json expects
    write_json([make_row(910 + i, "other") | bad_json[i] for i in range(len(bad_json))],
               HERE / "invalid_tickets.json")

    bad_xml = [
        {**csv_rows[0], "customer_email": "still-bad"},
    ]
    write_xml(bad_xml, HERE / "invalid_tickets.xml")

    # Malformed (won't parse at all)
    (HERE / "malformed.csv").write_text("col1,col2\n\"unterminated", encoding="utf-8")
    (HERE / "malformed.json").write_text("{not json", encoding="utf-8")
    (HERE / "malformed.xml").write_text("<tickets><ticket></tickets>", encoding="utf-8")


if __name__ == "__main__":
    main()
    print("Wrote sample + invalid fixtures.")
