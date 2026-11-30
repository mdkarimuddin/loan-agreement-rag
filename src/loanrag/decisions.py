"""Human-in-the-loop decision store. The model may only *propose*; humans apply or roll back."""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ALLOWED = frozenset({"approve", "refer", "decline"})


def db_path() -> Path:
    return Path(os.environ.get("LOANRAG_DECISIONS_DB", "data/decisions.db"))


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS proposals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            recommendation TEXT NOT NULL,
            rationale TEXT NOT NULL,
            cited_json TEXT NOT NULL,
            sources_json TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            decided_at TEXT,
            decided_by TEXT,
            previous_status TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            at TEXT NOT NULL,
            actor TEXT NOT NULL,
            action TEXT NOT NULL,
            proposal_id INTEGER,
            detail TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def _audit(conn: sqlite3.Connection, actor: str, action: str, proposal_id: int | None, detail: str) -> None:
    conn.execute(
        "INSERT INTO audit_log (at, actor, action, proposal_id, detail) VALUES (?,?,?,?,?)",
        (now_iso(), actor, action, proposal_id, detail[:2000]),
    )


def propose(
    *,
    question: str,
    recommendation: str,
    rationale: str,
    cited: list[str],
    sources: list[str],
    actor: str = "agent",
) -> dict:
    rec = recommendation.lower().strip()
    if rec not in ALLOWED:
        raise ValueError(f"recommendation must be one of {sorted(ALLOWED)}")
    conn = connect()
    try:
        cur = conn.execute(
            """
            INSERT INTO proposals
            (question, recommendation, rationale, cited_json, sources_json, status, created_at)
            VALUES (?,?,?,?,?,'pending',?)
            """,
            (
                question[:2000],
                rec,
                rationale[:4000],
                json.dumps(cited),
                json.dumps(sources),
                now_iso(),
            ),
        )
        pid = int(cur.lastrowid)
        _audit(conn, actor, "propose", pid, f"recommendation={rec}")
        conn.commit()
        return get(pid)
    finally:
        conn.close()


def get(proposal_id: int) -> dict:
    conn = connect()
    try:
        row = conn.execute("SELECT * FROM proposals WHERE id=?", (proposal_id,)).fetchone()
        if not row:
            raise KeyError(f"proposal {proposal_id} not found")
        return _row(row)
    finally:
        conn.close()


def list_pending() -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT * FROM proposals WHERE status='pending' ORDER BY id DESC LIMIT 100"
        ).fetchall()
        return [_row(r) for r in rows]
    finally:
        conn.close()


def list_recent(limit: int = 20) -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT * FROM proposals ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [_row(r) for r in rows]
    finally:
        conn.close()


def approve(proposal_id: int, *, actor: str = "human") -> dict:
    """Human confirms the draft. Status becomes the recommendation (approve/refer/decline)."""
    return _decide(proposal_id, apply=True, actor=actor)


def reject(proposal_id: int, *, actor: str = "human") -> dict:
    """Human rejects the draft; status=rejected. Does not apply the recommendation."""
    return _decide(proposal_id, apply=False, actor=actor)


def rollback(proposal_id: int, *, actor: str = "human") -> dict:
    """Undo a human decision back to pending (demo undo — not a bank core rollback)."""
    conn = connect()
    try:
        row = conn.execute("SELECT * FROM proposals WHERE id=?", (proposal_id,)).fetchone()
        if not row:
            raise KeyError(f"proposal {proposal_id} not found")
        if row["status"] == "pending":
            raise ValueError("proposal is already pending")
        prev = row["status"]
        conn.execute(
            """
            UPDATE proposals
            SET status='pending', decided_at=NULL, decided_by=NULL, previous_status=?
            WHERE id=?
            """,
            (prev, proposal_id),
        )
        _audit(conn, actor, "rollback", proposal_id, f"from={prev}")
        conn.commit()
        return get(proposal_id)
    finally:
        conn.close()


def _decide(proposal_id: int, *, apply: bool, actor: str) -> dict:
    if actor == "agent":
        raise PermissionError("only a human may approve or reject a proposal")
    conn = connect()
    try:
        row = conn.execute("SELECT * FROM proposals WHERE id=?", (proposal_id,)).fetchone()
        if not row:
            raise KeyError(f"proposal {proposal_id} not found")
        if row["status"] != "pending":
            raise ValueError(f"proposal {proposal_id} is not pending (status={row['status']})")
        new_status = row["recommendation"] if apply else "rejected"
        conn.execute(
            """
            UPDATE proposals
            SET status=?, decided_at=?, decided_by=?, previous_status='pending'
            WHERE id=?
            """,
            (new_status, now_iso(), actor, proposal_id),
        )
        action = "approve" if apply else "reject"
        _audit(conn, actor, action, proposal_id, f"status={new_status}")
        conn.commit()
        return get(proposal_id)
    finally:
        conn.close()


def audit_tail(limit: int = 50) -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def count_by_status() -> dict[str, int]:
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT status, COUNT(*) AS n FROM proposals GROUP BY status"
        ).fetchall()
        return {r["status"]: int(r["n"]) for r in rows}
    finally:
        conn.close()


def _row(row: sqlite3.Row) -> dict:
    d = dict(row)
    d["cited"] = json.loads(d.pop("cited_json"))
    d["sources"] = json.loads(d.pop("sources_json"))
    d["executed"] = False  # never disbursed / booked — demo only
    d["human_required_before_final"] = d["status"] == "pending"
    return d
