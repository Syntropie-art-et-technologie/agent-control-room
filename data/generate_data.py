"""Génère le registre des six agents fictifs de La Traverse des Brumes."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))

AGENTS = [
    {"id": "archive-agent", "name": "Agent Archives",
     "role": "Organisation documentaire",
     "authorized_ops": ["lire", "classifier", "proposer_metadonnees"],
     "approval_ops": ["publier"], "budget_ceiling_eur": "120.00"},
    {"id": "research-agent", "name": "Agent Recherche",
     "role": "Recherche institutionnelle",
     "authorized_ops": ["rechercher", "preparer_synthese"],
     "approval_ops": ["diffuser_externe"], "budget_ceiling_eur": "60.00"},
    {"id": "relations-agent", "name": "Agent Relations",
     "role": "Suivi des partenaires",
     "authorized_ops": ["lire_contacts", "proposer_maj"],
     "approval_ops": ["modifier_contacts"], "budget_ceiling_eur": "120.00"},
    {"id": "funding-agent", "name": "Agent Financements",
     "role": "Veille sur les financements",
     "authorized_ops": ["veiller", "preparer_fiche"],
     "approval_ops": ["deposer_candidature"], "budget_ceiling_eur": "80.00"},
    {"id": "production-agent", "name": "Agent Production",
     "role": "Suivi de production",
     "authorized_ops": ["suivre_echeances", "preparer_rapport"],
     "approval_ops": ["engager_depense"], "budget_ceiling_eur": "200.00"},
    {"id": "reporting-agent", "name": "Agent Rapports",
     "role": "Rapports d'activité",
     "authorized_ops": ["preparer_rapport"],
     "approval_ops": ["transmettre_officiel"], "budget_ceiling_eur": "120.00"},
]

if __name__ == "__main__":
    with open(os.path.join(HERE, "agents.json"), "w", encoding="utf-8") as f:
        json.dump({"institution": "La Traverse des Brumes (institution fictive)",
                   "agents": AGENTS}, f, ensure_ascii=False, indent=2)
    print(f"agents.json : {len(AGENTS)} agents")
