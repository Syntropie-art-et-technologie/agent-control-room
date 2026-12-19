"""Superviseur : permissions, validations humaines, budgets, pause.

Règles, appliquées avant chaque action et sans exception :
- une opération hors des listes de l'agent est refusée avant exécution ;
- une opération sensible suspend la tâche jusqu'à la décision explicite
  d'une personne nommée ; un refus humain vaut non-exécution ;
- une double approbation ne produit qu'une seule exécution ;
- le budget (Decimal) bloque toute nouvelle opération au-delà du
  plafond de l'agent ;
- la pause globale empêche toute nouvelle action ;
- un outil indisponible produit un incident et met la tâche en attente.
"""
from __future__ import annotations

import asyncio
from decimal import Decimal

from .model import (APPROVAL_GRANTED, APPROVAL_PENDING, APPROVAL_REFUSED,
                    TASK_BLOCKED, TASK_DONE, TASK_FAILED, TASK_RUNNING,
                    TASK_SUSPENDED, TASK_WAITING, Approval, Task)
from .store import Store


class ToolUnavailable(Exception):
    pass


class ApprovalError(Exception):
    pass


class Supervisor:
    def __init__(self, store: Store, tools: dict | None = None):
        self.store = store
        self.tools = tools or {}
        self.paused = False
        self._resume_event = asyncio.Event()
        self._resume_event.set()
        self._pending: dict[str, asyncio.Future] = {}
        self._approval_seq = 0

    # -- pause globale ------------------------------------------------------
    def pause_all(self, actor: str = "superviseur"):
        self.paused = True
        self._resume_event.clear()
        self.store.log(None, None, "pause", detail=f"pause globale par {actor}")

    def resume_all(self, actor: str = "superviseur"):
        self.paused = False
        self._resume_event.set()
        self.store.log(None, None, "resume", detail=f"reprise par {actor}")

    # -- validations ----------------------------------------------------------
    def pending_approvals(self) -> list[Approval]:
        return [a for a in self.store.approvals()
                if a.status == APPROVAL_PENDING]

    def _decide(self, approval_id: str, actor: str, granted: bool) -> Approval:
        ap = self.store.approval(approval_id)
        if ap is None:
            raise ApprovalError(f"Validation inconnue : {approval_id}")
        if ap.status != APPROVAL_PENDING:
            raise ApprovalError(
                f"Validation {approval_id} déjà décidée ({ap.status}) : "
                "une seule décision, une seule exécution.")
        if not actor or not actor.strip():
            raise ApprovalError("La décision exige le nom de la personne.")
        ap.status = APPROVAL_GRANTED if granted else APPROVAL_REFUSED
        ap.decided_by = actor
        self.store.save_approval(ap)
        self.store.log(ap.agent_id, ap.task_id,
                       "approval_granted" if granted else "approval_refused",
                       op=ap.op, detail=f"décision de {actor}")
        future = self._pending.pop(approval_id, None)
        if future is not None and not future.done():
            future.set_result(granted)
        return ap

    def approve(self, approval_id: str, actor: str) -> Approval:
        return self._decide(approval_id, actor, True)

    def refuse(self, approval_id: str, actor: str) -> Approval:
        return self._decide(approval_id, actor, False)

    # -- exécution --------------------------------------------------------------
    async def run_task(self, task: Task):
        agents = self.store.agents()
        agent = agents[task.agent_id]
        task.status = TASK_RUNNING
        self.store.save_task(task)
        self.store.log(task.agent_id, task.id, "task_created", detail=task.title)
        while task.current_step < len(task.steps):
            step = task.steps[task.current_step]
            if self.paused:
                task.status = TASK_SUSPENDED
                self.store.save_task(task)
                self.store.log(task.agent_id, task.id, "task_suspended",
                               op=step.op, detail="pause globale")
                await self._resume_event.wait()
                task.status = TASK_RUNNING
                self.store.save_task(task)
            # 1. Permissions : le refus précède toujours l'exécution.
            if step.op in agent.approval_ops:
                self._approval_seq += 1
                ap = Approval(id=f"ap-{task.id}-{task.current_step}",
                              task_id=task.id, agent_id=task.agent_id,
                              op=step.op)
                # Le futur est enregistré AVANT la publication de la
                # demande : aucune décision ne peut le manquer.
                future = asyncio.get_running_loop().create_future()
                self._pending[ap.id] = future
                self.store.save_approval(ap)
                task.status = TASK_SUSPENDED
                self.store.save_task(task)
                self.store.log(task.agent_id, task.id, "approval_requested",
                               op=step.op,
                               detail="validation humaine requise")
                granted = await future
                if not granted:
                    task.status = TASK_FAILED
                    self.store.save_task(task)
                    self.store.log(task.agent_id, task.id, "task_failed",
                                   op=step.op,
                                   detail="validation humaine refusée")
                    return task
                task.status = TASK_RUNNING
                self.store.save_task(task)
            elif step.op not in agent.authorized_ops:
                self.store.log(task.agent_id, task.id, "permission_denied",
                               op=step.op,
                               detail="opération hors des permissions de l'agent")
                task.status = TASK_FAILED
                self.store.save_task(task)
                self.store.log(task.agent_id, task.id, "task_failed",
                               op=step.op, detail="permission refusée")
                return task
            # 2. Budget : aucun dépassement n'est exécuté.
            cost = Decimal(step.cost_eur)
            spent = self.store.spent_by_agent(task.agent_id)
            if spent + cost > Decimal(agent.budget_ceiling_eur):
                self.store.log(task.agent_id, task.id, "budget_blocked",
                               op=step.op, cost_eur=step.cost_eur,
                               detail=(f"plafond {agent.budget_ceiling_eur} €, "
                                       f"déjà engagé {spent} €"))
                task.status = TASK_BLOCKED
                self.store.save_task(task)
                return task
            # 3. Outil : une indisponibilité devient un incident tracé.
            tool = self.tools.get(step.tool)
            try:
                if tool is not None:
                    tool(step)
            except ToolUnavailable as exc:
                self.store.log(task.agent_id, task.id, "incident",
                               op=step.op,
                               detail=f"outil {step.tool} indisponible : {exc}")
                task.status = TASK_WAITING
                self.store.save_task(task)
                return task
            # 4. Exécution simulée, journalisée avec son coût.
            self.store.log(task.agent_id, task.id, "step_executed",
                           op=step.op, cost_eur=step.cost_eur,
                           detail=step.description)
            task.current_step += 1
            self.store.save_task(task)
        task.status = TASK_DONE
        self.store.save_task(task)
        self.store.log(task.agent_id, task.id, "task_completed",
                       detail=task.title)
        return task
