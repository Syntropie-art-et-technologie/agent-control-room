"""Interface en ligne de commande de la salle de contrôle.

    python cli.py demo                 # rejoue le scénario complet
    python cli.py stats                # compteurs de la base
    python cli.py dashboard sortie.html
    python cli.py journal journal.jsonl
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from controlroom import report, simulate  # noqa: E402
from controlroom.store import Store  # noqa: E402


def cmd_demo(args):
    if os.path.exists(args.db):
        os.unlink(args.db)
    store = Store(args.db)
    asyncio.run(simulate.run_scenario(store))
    s = report.stats(store)
    print(f"Scénario terminé : {s['taches']} tâches, {s['evenements']} événements")
    print(f"  tâches par statut : {s['taches_par_statut']}")
    print(f"  validations : {s['validations']}")
    print(f"  refus de permission : {s['refus_permission']}, "
          f"blocages budget : {s['blocages_budget']}, incidents : {s['incidents']}")
    for agent_id, a in s["agents"].items():
        print(f"  {agent_id} : {a['depenses_eur']} € engagés "
              f"(plafond {a['plafond_eur']} €)")
    store.close()


def cmd_stats(args):
    store = Store(args.db)
    print(json.dumps(report.stats(store), ensure_ascii=False, indent=2))
    store.close()


def cmd_dashboard(args):
    store = Store(args.db)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(report.dashboard_html(store))
    print(f"Tableau de bord écrit : {args.out}")
    store.close()


def cmd_journal(args):
    store = Store(args.db)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(report.export_journal_jsonl(store))
    print(f"Journal exporté : {args.out}")
    store.close()


def main():
    parser = argparse.ArgumentParser(description="Salle de contrôle d'agents IA — Syntropie")
    parser.add_argument("--db", default="controlroom.db")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo")
    sub.add_parser("stats")
    p = sub.add_parser("dashboard"); p.add_argument("out")
    p = sub.add_parser("journal"); p.add_argument("out")
    args = parser.parse_args()
    {"demo": cmd_demo, "stats": cmd_stats, "dashboard": cmd_dashboard,
     "journal": cmd_journal}[args.cmd](args)


if __name__ == "__main__":
    main()
