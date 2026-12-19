"""Simulation locale : outils factices et scénario complet de démonstration.

Toutes les opérations externes sont simulées. Le scénario rejoue une
journée de La Traverse des Brumes : 60 tâches, 12 demandes de
validation (9 approuvées, 3 refusées par des personnes nommées),
5 opérations refusées par les permissions, 4 incidents d'outils et
3 blocages budgétaires — les situations mêmes que la salle de
contrôle existe pour rendre visibles.
"""
from __future__ import annotations

import asyncio
import json
import os

from .model import Step, Task
from .store import Store
from .supervisor import Supervisor, ToolUnavailable

HERE = os.path.dirname(os.path.abspath(__file__))
AGENTS_JSON = os.path.join(HERE, "..", "data", "agents.json")

DOWN_TOOLS = {"ocr_archive", "veille_externe", "api_partenaire", "scan_3d"}
HUMANS = ["Marie Aubert", "Paul Marchand", "Sofia Ricci", "Nora Petit"]
# Décisions humaines scriptées : ces demandes seront refusées.
REFUSED = {"archive-agent-08", "funding-agent-06", "production-agent-08"}


def make_tools() -> dict:
    def ok(step):
        return {"ok": True}

    def down(step):
        raise ToolUnavailable("service simulé hors ligne pour la démonstration")
    tools = {}
    for name in ("lecture", "classification", "redaction", "recherche",
                 "registre", "veille", "comptabilite", "envoi", "base"):
        tools[name] = ok
    for name in DOWN_TOOLS:
        tools[name] = down
    return tools


def S(op, tool, cost, desc):
    return Step(op=op, tool=tool, cost_eur=cost, description=desc)


def build_tasks() -> list[Task]:
    tasks: list[Task] = []

    def add(agent, num, title, steps):
        tasks.append(Task(id=f"{agent}-{num:02d}", agent_id=agent,
                          title=title, steps=steps))

    # archive-agent — 6 auto, 2 validations, 1 refus, 1 incident
    for i in range(1, 7):
        add("archive-agent", i, f"Classement du fonds photographique, lot {i}",
            [S("lire", "lecture", "2.00", "lecture du lot"),
             S("classifier", "classification", "3.00", "classification"),
             S("proposer_metadonnees", "registre", "1.50", "métadonnées proposées")])
    add("archive-agent", 7, "Publication du catalogue du fonds A",
        [S("proposer_metadonnees", "registre", "1.50", "préparation"),
         S("publier", "envoi", "3.00", "publication du catalogue")])
    add("archive-agent", 8, "Publication du catalogue du fonds B",
        [S("proposer_metadonnees", "registre", "1.50", "préparation"),
         S("publier", "envoi", "3.00", "publication du catalogue")])
    add("archive-agent", 9, "Dépôt d'une candidature (hors rôle)",
        [S("deposer_candidature", "envoi", "0.00", "tentative hors permissions")])
    add("archive-agent", 10, "Numérisation OCR du registre 1987",
        [S("classifier", "ocr_archive", "4.00", "OCR du registre")])

    # research-agent — 6 auto, 2 validations, 1 refus, 1 budget
    for i in range(1, 7):
        add("research-agent", i, f"Synthèse institutionnelle n° {i}",
            [S("rechercher", "recherche", "3.00", "recherche documentaire"),
             S("preparer_synthese", "redaction", "3.00", "synthèse")])
    add("research-agent", 7, "Diffusion externe de la synthèse annuelle",
        [S("preparer_synthese", "redaction", "2.00", "préparation"),
         S("diffuser_externe", "envoi", "2.00", "diffusion externe")])
    add("research-agent", 8, "Diffusion externe du dossier partenaires",
        [S("preparer_synthese", "redaction", "2.00", "préparation"),
         S("diffuser_externe", "envoi", "2.00", "diffusion externe")])
    add("research-agent", 9, "Engagement d'une dépense (hors rôle)",
        [S("engager_depense", "comptabilite", "0.00", "tentative hors permissions")])
    add("research-agent", 10, "Interrogation de la base documentaire payante",
        [S("rechercher", "base", "30.00", "accès base payante")])

    # relations-agent — 6 auto, 2 validations, 1 refus, 1 incident
    for i in range(1, 7):
        add("relations-agent", i, f"Revue des partenaires, vague {i}",
            [S("lire_contacts", "registre", "2.00", "lecture des fiches"),
             S("proposer_maj", "registre", "2.00", "mises à jour proposées")])
    add("relations-agent", 7, "Modification définitive de la fiche Fondation Hélia",
        [S("proposer_maj", "registre", "2.00", "préparation"),
         S("modifier_contacts", "registre", "2.00", "modification définitive")])
    add("relations-agent", 8, "Modification définitive de la fiche Université de Kyoto",
        [S("proposer_maj", "registre", "2.00", "préparation"),
         S("modifier_contacts", "registre", "2.00", "modification définitive")])
    add("relations-agent", 9, "Publication d'un communiqué (hors rôle)",
        [S("publier", "envoi", "0.00", "tentative hors permissions")])
    add("relations-agent", 10, "Synchronisation du registre partenaires",
        [S("lire_contacts", "api_partenaire", "2.00", "synchronisation")])

    # funding-agent — 5 auto, 2 validations, 1 refus, 1 incident, 1 budget
    for i in range(1, 6):
        add("funding-agent", i, f"Fiche d'opportunité n° {i}",
            [S("veiller", "veille", "3.00", "veille des appels"),
             S("preparer_fiche", "redaction", "3.00", "fiche d'opportunité")])
    add("funding-agent", 6, "Dépôt de la candidature « Matières instables »",
        [S("preparer_fiche", "redaction", "3.00", "préparation"),
         S("deposer_candidature", "envoi", "3.00", "dépôt de candidature")])
    add("funding-agent", 7, "Dépôt de la candidature « Champs d'écoute »",
        [S("preparer_fiche", "redaction", "3.00", "préparation"),
         S("deposer_candidature", "envoi", "3.00", "dépôt de candidature")])
    add("funding-agent", 8, "Modification des contacts (hors rôle)",
        [S("modifier_contacts", "registre", "0.00", "tentative hors permissions")])
    add("funding-agent", 9, "Veille externe des fondations européennes",
        [S("veiller", "veille_externe", "3.00", "veille externe")])
    add("funding-agent", 10, "Fiche d'opportunité sur base payante premium",
        [S("preparer_fiche", "base", "55.00", "accès premium")])

    # production-agent — 6 auto, 2 validations, 1 incident, 1 budget
    for i in range(1, 7):
        add("production-agent", i, f"Suivi de production, semaine {i}",
            [S("suivre_echeances", "registre", "3.00", "échéances"),
             S("preparer_rapport", "redaction", "3.00", "rapport de production")])
    add("production-agent", 7, "Engagement : location du matériel d'exposition",
        [S("preparer_rapport", "redaction", "3.00", "justificatif"),
         S("engager_depense", "comptabilite", "45.00", "location matériel")])
    add("production-agent", 8, "Engagement : transport des œuvres",
        [S("preparer_rapport", "redaction", "3.00", "justificatif"),
         S("engager_depense", "comptabilite", "45.00", "transport des œuvres")])
    add("production-agent", 9, "Relevé 3D de la Grande halle",
        [S("suivre_echeances", "scan_3d", "5.00", "relevé 3D")])
    add("production-agent", 10, "Consolidation annuelle de production",
        [S("preparer_rapport", "redaction", "125.00", "consolidation annuelle")])

    # reporting-agent — 7 auto, 2 validations, 1 refus
    for i in range(1, 8):
        add("reporting-agent", i, f"Rapport d'activité, partie {i}",
            [S("preparer_rapport", "redaction", "3.00", "préparation du rapport")])
    add("reporting-agent", 8, "Transmission officielle du rapport annuel",
        [S("preparer_rapport", "redaction", "2.00", "préparation"),
         S("transmettre_officiel", "envoi", "2.00", "transmission officielle")])
    add("reporting-agent", 9, "Transmission officielle du bilan semestriel",
        [S("preparer_rapport", "redaction", "2.00", "préparation"),
         S("transmettre_officiel", "envoi", "2.00", "transmission officielle")])
    add("reporting-agent", 10, "Diffusion externe d'un dossier (hors rôle)",
        [S("diffuser_externe", "envoi", "0.00", "tentative hors permissions")])
    return tasks


def load_agents(store: Store):
    with open(AGENTS_JSON, encoding="utf-8") as f:
        data = json.load(f)
    from .model import Agent
    for a in data["agents"]:
        store.save_agent(Agent(**a))


async def run_scenario(store: Store) -> Supervisor:
    """Exécute les 60 tâches, agent par agent. Les humains simulés
    décident des validations en attente, chacun sous son nom, selon
    le script de la démonstration (trois refus nommés)."""
    load_agents(store)
    supervisor = Supervisor(store, tools=make_tools())
    tasks = build_tasks()
    for task in tasks:
        store.save_task(task)
    decided = 0
    for agent_id in sorted({t.agent_id for t in tasks}):
        for task in [t for t in tasks if t.agent_id == agent_id]:
            runner = asyncio.create_task(supervisor.run_task(task))
            while not runner.done():
                for ap in supervisor.pending_approvals():
                    actor = HUMANS[decided % len(HUMANS)]
                    decided += 1
                    if ap.task_id in REFUSED:
                        supervisor.refuse(ap.id, actor)
                    else:
                        supervisor.approve(ap.id, actor)
                await asyncio.sleep(0.005)
            await runner
    return supervisor


def scenario_stats(store: Store) -> dict:
    events = store.events()
    counts: dict[str, int] = {}
    for e in events:
        counts[e["type"]] = counts.get(e["type"], 0) + 1
    tasks = store.tasks()
    by_status: dict[str, int] = {}
    for t in tasks:
        by_status[t.status] = by_status.get(t.status, 0) + 1
    return {"evenements": len(events), "par_type": counts,
            "taches": len(tasks), "taches_par_statut": by_status,
            "validations": len(store.approvals())}
