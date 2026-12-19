"""Modèle de données de la salle de contrôle.

Schéma d'événement commun (composé localement — la spécification
d'origine annonçait ce schéma sans le fournir) :

    {seq, timestamp, agent_id, task_id, type, op, cost_eur, detail}

Types d'événements : task_created, step_executed, permission_denied,
approval_requested, approval_granted, approval_refused, budget_blocked,
incident, task_suspended, task_completed, task_failed, task_waiting,
pause, resume. Ce schéma pourra être consommé par ai-governance-register
et ai-evaluation-lab.
"""
from __future__ import annotations

from dataclasses import dataclass, field

TASK_PENDING = "en_attente"
TASK_RUNNING = "en_cours"
TASK_SUSPENDED = "suspendue"      # en attente d'une validation humaine
TASK_BLOCKED = "bloquee"          # budget dépassé
TASK_WAITING = "en_attente_incident"  # outil indisponible
TASK_DONE = "terminee"
TASK_FAILED = "echouee"           # permission refusée ou validation refusée

APPROVAL_PENDING = "en_attente"
APPROVAL_GRANTED = "approuvee"
APPROVAL_REFUSED = "refusee"


@dataclass
class Agent:
    id: str
    name: str
    role: str
    authorized_ops: list[str]          # opérations autonomes
    approval_ops: list[str]            # opérations sous validation humaine
    budget_ceiling_eur: str = "120.00"  # Decimal sérialisé


@dataclass
class Step:
    op: str
    tool: str
    cost_eur: str = "0.00"
    description: str = ""


@dataclass
class Task:
    id: str
    agent_id: str
    title: str
    steps: list[Step] = field(default_factory=list)
    status: str = TASK_PENDING
    current_step: int = 0


@dataclass
class Approval:
    id: str
    task_id: str
    agent_id: str
    op: str
    status: str = APPROVAL_PENDING
    decided_by: str | None = None
