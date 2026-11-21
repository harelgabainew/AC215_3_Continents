"""Local, transactional USD reservation ledger for explicit Vertex evaluation.

Not imported by production. The November 21 approval is a $5 total validation
cap, not a production spending authorization. Conservative reservations survive
failed/uncertain calls. Prices are operator-supplied and recorded with a source.
"""
from datetime import datetime, timezone
from dataclasses import replace
from decimal import Decimal, ROUND_CEILING
import json
from pathlib import Path
import sqlite3
from uuid import uuid4


class ValidationBudget:
    def __init__(self, path, *, cap_usd="5", input_per_million="0.75", output_per_million="3.75", require_existing=False):
        self.path = Path(path)
        if require_existing:
            if not self.path.is_file():
                raise ValueError("Validation continuation requires the existing USD ledger")
            try:
                with sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True) as db:
                    populated = db.execute("SELECT COUNT(*) FROM calls").fetchone()[0]
                    configured = db.execute("SELECT COUNT(*) FROM budget_config WHERE id=1").fetchone()[0]
                if not populated or configured != 1:
                    raise ValueError("Validation continuation cannot use a new or empty USD ledger")
            except sqlite3.Error:
                raise ValueError("Validation continuation requires the original populated USD ledger") from None
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.cap = int(Decimal(cap_usd) * 1_000_000)
        self.input_rate, self.output_rate = Decimal(input_per_million), Decimal(output_per_million)
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS budget_config (id INTEGER PRIMARY KEY, cap INTEGER, input_rate TEXT, output_rate TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS calls (id TEXT PRIMARY KEY, created TEXT, reserved INTEGER, charged INTEGER, input_tokens INTEGER, output_tokens INTEGER, status TEXT)")
            existing = db.execute("SELECT cap,input_rate,output_rate FROM budget_config WHERE id=1").fetchone()
            settings = (self.cap, str(self.input_rate), str(self.output_rate))
            if existing is not None and existing != settings:
                raise ValueError("Existing evaluation budget/rates cannot be silently changed")
            db.execute("INSERT OR IGNORE INTO budget_config VALUES(1,?,?,?)", settings)

    def cost(self, usage):
        return int((Decimal(usage.get("input_tokens", 0)) * self.input_rate +
                    Decimal(usage.get("output_tokens", 0)) * self.output_rate).to_integral_value(rounding=ROUND_CEILING))

    def reserve(self, usage):
        value, call_id = self.cost(usage), uuid4().hex
        with sqlite3.connect(self.path) as db:
            db.execute("BEGIN IMMEDIATE")
            spent = db.execute("SELECT COALESCE(SUM(charged),0) FROM calls").fetchone()[0]
            active_cap = db.execute("SELECT cap FROM budget_config WHERE id=1").fetchone()[0]
            if spent + value > active_cap:
                raise ValueError("Vertex validation spending cap reached")
            db.execute("INSERT INTO calls VALUES(?,?,?,?,?,?,?)", (call_id, datetime.now(timezone.utc).isoformat(),
                value, value, usage.get("input_tokens", 0), usage.get("output_tokens", 0), "reserved_or_uncertain"))
        return call_id

    def finish(self, call_id, usage):
        with sqlite3.connect(self.path) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT reserved,status FROM calls WHERE id=?", (call_id,)).fetchone()
            if row is None or row[1] != "reserved_or_uncertain":
                raise ValueError("Unknown or completed validation call")
            amount = self.cost(usage)
            db.execute("UPDATE calls SET charged=?,input_tokens=?,output_tokens=?,status=? WHERE id=?",
                (amount, usage.get("input_tokens", 0), usage.get("output_tokens", 0), "measured", call_id))
            if amount > row[0]:
                # Actual usage must still be recorded; stop all later inference.
                db.execute("UPDATE budget_config SET cap=0 WHERE id=1")
                db.commit()
                raise ValueError("Provider usage exceeded conservative reservation; validation stopped")

    def report(self):
        with sqlite3.connect(self.path) as db:
            db.row_factory = sqlite3.Row
            rows = [dict(row) for row in db.execute("SELECT * FROM calls ORDER BY created")]
        charged = sum(row["charged"] for row in rows)
        return {"cap_usd": self.cap / 1_000_000, "accounted_usd": charged / 1_000_000,
            "remaining_usd": (self.cap-charged)/1_000_000, "calls": rows,
            "pricing": {"input_per_million_usd": str(self.input_rate), "output_per_million_usd": str(self.output_rate),
                "model": "gemini-3.8-flash", "checked": "2026-11-21", "valid_through": "2026-12-31",
                "source": "https://cloud.google.com/gemini-enterprise-agent-platform/generative-ai/pricing"},
            "scope": "Vertex text generation validation only; not final billing, Jev charges or cloud resource cost."}


class BudgetControl:
    def __init__(self, control, ledger):
        self.control, self.ledger, self.calls = control, ledger, {}

    def __getattr__(self, name):
        return getattr(self.control, name)

    def begin_call(self, provider, reservation):
        if provider != "vertex":
            raise ValueError("Validation ledger only permits the approved Vertex provider")
        budget_id = self.ledger.reserve(reservation)
        call_id = self.control.begin_call(provider, reservation)
        self.calls[call_id] = (budget_id, reservation)
        return call_id

    def finish_call(self, call_id, usage):
        budget_id, reserved = self.calls[call_id]
        if any(key not in usage for key in ("input_tokens", "output_tokens")):
            raise ValueError("Measured token usage is required before releasing cost reservations")
        self.ledger.finish(budget_id, usage)
        self.control.finish_call(call_id, usage)


class BudgetedGenerator:
    def __init__(self, generator, ledger):
        if generator.provider != "vertex" or generator.model != "gemini-3.8-flash":
            raise ValueError("This ledger is restricted to the approved model/provider")
        self.generator, self.ledger = generator, ledger

    def generate(self, messages, schema, control, *, diagnostic_observer=None):
        generator = replace(self.generator, diagnostic_observer=diagnostic_observer) if diagnostic_observer is not None else self.generator
        return generator.generate(messages, schema, BudgetControl(control, self.ledger))
