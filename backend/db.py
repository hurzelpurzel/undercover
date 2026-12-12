"""The UnderCover database."""

import json
import os
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

DATA = Path(__file__).resolve().parent.parent / "data"
DEFAULT_PATH = Path(__file__).resolve().parent / "undercover.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS claims (
    claim_id TEXT PRIMARY KEY,
    policy_id TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    claim_type TEXT NOT NULL,
    submitted_on TEXT NOT NULL,
    incident_date TEXT NOT NULL,
    incident_location TEXT NOT NULL,
    summary TEXT NOT NULL,
    story TEXT NOT NULL,
    items TEXT NOT NULL,
    amount_claimed REAL NOT NULL,
    documents TEXT NOT NULL,
    status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS policies (
    policy_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    plan TEXT NOT NULL,
    add_ons TEXT NOT NULL,
    purchased_on TEXT NOT NULL,
    sold_through TEXT NOT NULL,
    trip TEXT NOT NULL,
    travelers TEXT NOT NULL,
    status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS customers (
    customer_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT NOT NULL,
    date_of_birth TEXT NOT NULL,
    address TEXT NOT NULL,
    customer_since TEXT NOT NULL,
    previous_claims TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS decisions (
    claim_id TEXT PRIMARY KEY,
    outcome TEXT NOT NULL,
    payout REAL NOT NULL,
    explanation TEXT NOT NULL,
    policy_section TEXT NOT NULL,
    decided_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS payments (
    claim_id TEXT PRIMARY KEY,
    amount REAL NOT NULL,
    paid_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS steps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""

CLEAR = """
DELETE FROM steps;
DELETE FROM payments;
DELETE FROM decisions;
DELETE FROM claims;
DELETE FROM policies;
DELETE FROM customers;
DELETE FROM settings;
"""


def path() -> Path:
    """Return the database file, from UNDERCOVER_DB if it is set."""
    return Path(os.getenv("UNDERCOVER_DB", DEFAULT_PATH))


def now() -> str:
    """Return the current time in UTC."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    """Open the database with rows that can be read by name."""
    connection = sqlite3.connect(path(), timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


def init() -> None:
    """Create and seed the database when it is empty."""
    with connect() as connection:
        connection.executescript(SCHEMA)
        row = connection.execute("SELECT COUNT(*) FROM claims").fetchone()
        if row[0] == 0:
            load(connection)


def reset() -> None:
    """Clear the database and load the data in data/ again."""
    with connect() as connection:
        connection.executescript(SCHEMA)
        connection.executescript(CLEAR)
        load(connection)


def load(connection: sqlite3.Connection) -> None:
    """Load the claims, policies, customers, company settings and policy wording."""
    company = read_json("company.json")
    wording = (DATA / "policy_wording.md").read_text(encoding="utf-8")
    connection.executemany(
        "INSERT INTO settings (key, value) VALUES (?, ?)",
        [
            ("approval_limit", json.dumps(company["payout_approval_limit"])),
            ("currency", json.dumps(company["currency"])),
            ("policy_wording", json.dumps(wording)),
        ],
    )
    connection.executemany(
        "INSERT INTO claims (claim_id, policy_id, customer_id, claim_type, "
        "submitted_on, incident_date, incident_location, summary, story, items, "
        "amount_claimed, documents, status) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                claim["claim_id"],
                claim["policy_id"],
                claim["customer_id"],
                claim["claim_type"],
                claim["submitted_on"],
                claim["incident_date"],
                claim["incident_location"],
                claim["summary"],
                claim["story"],
                json.dumps(claim["items"]),
                claim["amount_claimed"],
                json.dumps(claim["documents"]),
                "waiting",
            )
            for claim in read_json("claims.json")
        ],
    )
    connection.executemany(
        "INSERT INTO policies (policy_id, customer_id, plan, add_ons, purchased_on, "
        "sold_through, trip, travelers, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                policy["policy_id"],
                policy["customer_id"],
                policy["plan"],
                json.dumps(policy["add_ons"]),
                policy["purchased_on"],
                policy["sold_through"],
                json.dumps(policy["trip"]),
                json.dumps(policy["travelers"]),
                policy["status"],
            )
            for policy in read_json("policies.json")
        ],
    )
    connection.executemany(
        "INSERT INTO customers (customer_id, name, email, phone, date_of_birth, "
        "address, customer_since, previous_claims) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                customer["customer_id"],
                customer["name"],
                customer["email"],
                customer["phone"],
                customer["date_of_birth"],
                json.dumps(customer["address"]),
                customer["customer_since"],
                json.dumps(customer["previous_claims"]),
            )
            for customer in read_json("customers.json")
        ],
    )


def read_json(name: str) -> Any:
    """Read one of the seed data files."""
    return json.loads((DATA / name).read_text(encoding="utf-8"))
