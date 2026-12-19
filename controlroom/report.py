"""Tableau de bord (HTML autonome) et export du journal (JSONL)."""
from __future__ import annotations

import html
import json
from datetime import date

from .store import Store


def stats(store: Store) -> dict:
    events = store.events()
    by_type: dict[str, int] = {}
    for e in events:
        by_type[e["type"]] = by_type.get(e["type"], 0) + 1
    agents = {}
    for agent in store.agents().values():
        agents[agent.id] = {
            "nom": agent.name,
            "depenses_eur": str(store.spent_by_agent(agent.id)),
            "plafond_eur": agent.budget_ceiling_eur,
        }
    tasks = store.tasks()
    by_status: dict[str, int] = {}
    for t in tasks:
        by_status[t.status] = by_status.get(t.status, 0) + 1
    approvals = store.approvals()
    return {
        "evenements": len(events),
        "evenements_par_type": by_type,
        "agents": agents,
        "taches": len(tasks),
        "taches_par_statut": by_status,
        "validations": {
            "total": len(approvals),
            "approuvees": sum(1 for a in approvals if a.status == "approuvee"),
            "refusees": sum(1 for a in approvals if a.status == "refusee"),
            "en_attente": sum(1 for a in approvals if a.status == "en_attente"),
        },
        "incidents": by_type.get("incident", 0),
        "refus_permission": by_type.get("permission_denied", 0),
        "blocages_budget": by_type.get("budget_blocked", 0),
    }


def export_journal_jsonl(store: Store) -> str:
    lines = []
    for e in store.events():
        lines.append(json.dumps({
            "seq": e["seq"], "timestamp": e["ts"], "agent_id": e["agent_id"],
            "task_id": e["task_id"], "type": e["type"], "op": e["op"],
            "cost_eur": e["cost_eur"], "detail": e["detail"],
        }, ensure_ascii=False))
    return "\n".join(lines) + "\n"


def dashboard_html(store: Store) -> str:
    s = stats(store)
    agent_rows = "".join(
        f"<tr><td>{html.escape(a['nom'])}</td><td>{html.escape(a['depenses_eur'])} €</td>"
        f"<td>{html.escape(a['plafond_eur'])} €</td></tr>"
        for a in s["agents"].values())
    task_rows = "".join(
        f"<li>{html.escape(k)} : {v}</li>"
        for k, v in sorted(s["taches_par_statut"].items()))
    incidents = [e for e in store.events()
                 if e["type"] in ("incident", "permission_denied", "budget_blocked")]
    incident_rows = "".join(
        f"<tr><td>{html.escape(e['type'])}</td><td>{html.escape(e['task_id'] or '')}</td>"
        f"<td>{html.escape(e['op'] or '')}</td><td>{html.escape(e['detail'] or '')}</td></tr>"
        for e in incidents)
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<title>Salle de contrôle des agents — La Traverse des Brumes (données fictives)</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem;color:#111}}
table{{border-collapse:collapse}}td,th{{border:1px solid #999;padding:.35rem}}
@media print{{body{{margin:1rem}}}}</style></head><body>
<h1>Salle de contrôle des agents IA</h1>
<p>Institution fictive : <strong>La Traverse des Brumes</strong> — généré le {date.today().isoformat()}.
Toutes les opérations sont simulées.</p>
<h2>Vue d'ensemble</h2>
<ul>
<li>Tâches : {s['taches']} — événements journalisés : {s['evenements']}</li>
<li>Validations humaines : {s['validations']['approuvees']} approuvées,
{s['validations']['refusees']} refusées, {s['validations']['en_attente']} en attente</li>
<li>Refus de permission : {s['refus_permission']} — blocages budgétaires : {s['blocages_budget']}
— incidents : {s['incidents']}</li>
</ul>
<h2>Tâches par statut</h2><ul>{task_rows}</ul>
<h2>Budgets par agent</h2>
<table><tr><th>Agent</th><th>Engagé</th><th>Plafond</th></tr>{agent_rows}</table>
<h2>Incidents, refus et blocages</h2>
<table><tr><th>Type</th><th>Tâche</th><th>Opération</th><th>Détail</th></tr>{incident_rows}</table>
</body></html>"""
