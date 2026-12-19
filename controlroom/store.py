"""Persistance SQLite : agents, tâches, validations, journal d'événements.

Le journal est aussi exportable en JSONL. Les états survivent au
redémarrage : une tâche suspendue le reste, et aucune action sensible
n'est réexécutée automatiquement.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from decimal import Decimal

from .model import Agent, Approval, Step, Task

SCHEMA = """
CREATE TABLE IF NOT EXISTS agents (id TEXT PRIMARY KEY, name TEXT,
    role TEXT, authorized_ops TEXT, approval_ops TEXT, budget_ceiling TEXT);
CREATE TABLE IF NOT EXISTS tasks (id TEXT PRIMARY KEY, agent_id TEXT,
    title TEXT, steps TEXT, status TEXT, current_step INTEGER);
CREATE TABLE IF NOT EXISTS approvals (id TEXT PRIMARY KEY, task_id TEXT,
    agent_id TEXT, op TEXT, status TEXT, decided_by TEXT);
CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL, agent_id TEXT, task_id TEXT, type TEXT NOT NULL,
    op TEXT, cost_eur TEXT, detail TEXT);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path: str):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self.db.commit()

    def close(self):
        self.db.close()

    # -- agents -----------------------------------------------------------
    def save_agent(self, agent: Agent):
        self.db.execute(
            "INSERT OR REPLACE INTO agents VALUES (?,?,?,?,?,?)",
            (agent.id, agent.name, agent.role,
             json.dumps(agent.authorized_ops), json.dumps(agent.approval_ops),
             agent.budget_ceiling_eur))
        self.db.commit()

    def agents(self) -> dict[str, Agent]:
        return {r["id"]: Agent(r["id"], r["name"], r["role"],
                               json.loads(r["authorized_ops"]),
                               json.loads(r["approval_ops"]),
                               r["budget_ceiling"])
                for r in self.db.execute("SELECT * FROM agents")}

    # -- tâches -------------------------------------------------------------
    def save_task(self, task: Task):
        self.db.execute(
            "INSERT OR REPLACE INTO tasks VALUES (?,?,?,?,?,?)",
            (task.id, task.agent_id, task.title,
             json.dumps([vars(s) for s in task.steps]),
             task.status, task.current_step))
        self.db.commit()

    def tasks(self) -> list[Task]:
        out = []
        for r in self.db.execute("SELECT * FROM tasks ORDER BY id"):
            out.append(Task(r["id"], r["agent_id"], r["title"],
                            [Step(**s) for s in json.loads(r["steps"])],
                            r["status"], r["current_step"]))
        return out

    def task(self, task_id: str) -> Task | None:
        for t in self.tasks():
            if t.id == task_id:
                return t
        return None

    # -- validations ----------------------------------------------------------
    def save_approval(self, ap: Approval):
        self.db.execute(
            "INSERT OR REPLACE INTO approvals VALUES (?,?,?,?,?,?)",
            (ap.id, ap.task_id, ap.agent_id, ap.op, ap.status, ap.decided_by))
        self.db.commit()

    def approvals(self) -> list[Approval]:
        return [Approval(r["id"], r["task_id"], r["agent_id"], r["op"],
                         r["status"], r["decided_by"])
                for r in self.db.execute("SELECT * FROM approvals ORDER BY id")]

    def approval(self, approval_id: str) -> Approval | None:
        for a in self.approvals():
            if a.id == approval_id:
                return a
        return None

    # -- événements -------------------------------------------------------------
    def log(self, agent_id, task_id, type_, op=None, cost_eur=None, detail=""):
        self.db.execute(
            "INSERT INTO events (ts, agent_id, task_id, type, op, cost_eur,"
            " detail) VALUES (?,?,?,?,?,?,?)",
            (_now(), agent_id, task_id, type_, op,
             str(cost_eur) if cost_eur is not None else None, detail))
        self.db.commit()

    def events(self) -> list[dict]:
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM events ORDER BY seq")]

    def spent_by_agent(self, agent_id: str) -> Decimal:
        total = Decimal("0")
        for r in self.db.execute(
                "SELECT cost_eur FROM events WHERE agent_id=? "
                "AND type='step_executed' AND cost_eur IS NOT NULL",
                (agent_id,)):
            total += Decimal(r["cost_eur"])
        return total
