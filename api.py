"""API HTTP optionnelle (FastAPI) — lecture de la salle de contrôle.

    pip install -r requirements.txt
    uvicorn api:app --reload
"""
from __future__ import annotations

import os

from fastapi import FastAPI

from controlroom import report
from controlroom.store import Store

DB = os.environ.get("CONTROLROOM_DB", "controlroom.db")
app = FastAPI(title="Syntropie — Salle de contrôle d'agents IA")


@app.get("/stats")
def stats_view():
    store = Store(DB)
    out = report.stats(store)
    store.close()
    return out


@app.get("/agents")
def agents_view():
    store = Store(DB)
    out = {a.id: {"nom": a.name, "role": a.role,
                  "operations_autonomes": a.authorized_ops,
                  "operations_sous_validation": a.approval_ops,
                  "plafond_eur": a.budget_ceiling_eur,
                  "engage_eur": str(store.spent_by_agent(a.id))}
           for a in store.agents().values()}
    store.close()
    return out


@app.get("/evenements")
def events_view():
    store = Store(DB)
    out = store.events()
    store.close()
    return out
