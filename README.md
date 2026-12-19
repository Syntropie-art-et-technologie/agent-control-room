# agent-control-room — superviser les agents IA avant de leur confier des clés

*Un projet du laboratoire public de [Syntropie](https://syntropie.netlify.app), agence de production et d'ingénierie culturelle — Paris.*
*Contact : syntropie.art@gmail.com · GitHub : [Syntropie-art-et-technologie](https://github.com/Syntropie-art-et-technologie)*

---

## Français

### Ce que démontre ce projet

La demande systémique n° 6 du classement Syntropie 2027 — **agents IA en production et supervision** (87/100) : donner à une organisation les moyens de visualiser, contrôler et interrompre les opérations de ses agents IA.

Il prolonge le framework d'orchestration du laboratoire : le framework existant organise l'exécution des agents ; ce dépôt fournit l'infrastructure indépendante de supervision — permissions, budgets, validations humaines et traçabilité.

### Fonctionnalités

1. **Registre des agents** — chaque agent, son rôle, son statut, ses opérations autonomes et ses opérations sous validation.
2. **Journal d'exécution** — tâches, étapes, erreurs et résultats, dans un schéma d'événement commun exportable en JSONL.
3. **Contrôle des permissions** — une opération hors des listes de l'agent est refusée **avant** exécution.
4. **Validation humaine** — une opération sensible suspend la tâche jusqu'à la décision explicite d'une personne nommée ; un refus vaut non-exécution ; une double approbation ne produit qu'une seule exécution.
5. **Gestion des budgets** — montants en `Decimal` ; toute opération qui dépasserait le plafond de l'agent est bloquée avant exécution.
6. **Pause et arrêt** — la pause globale suspend les tâches en attente et empêche toute nouvelle action ; la reprise est journalisée.
7. **Tableau de bord** — coûts par agent, erreurs, validations, incidents et historique, en page HTML autonome.
8. **Persistance** — les états survivent au redémarrage ; une tâche suspendue le reste, et aucune action sensible n'est réexécutée automatiquement.

### Architecture

```
agent-control-room/
├── controlroom/
│   ├── model.py      # agents, tâches, validations, schéma d'événement commun
│   ├── store.py      # persistance SQLite + journal d'événements
│   ├── supervisor.py # permissions, validations, budgets (Decimal), pause globale
│   ├── simulate.py   # outils simulés et scénario complet de démonstration
│   └── report.py     # tableau de bord HTML et export du journal JSONL
├── cli.py            # demo, stats, dashboard, journal
├── api.py            # API HTTP optionnelle (FastAPI)
├── data/
│   ├── generate_data.py  # registre des six agents fictifs
│   └── agents.json
├── tests/            # 9 tests unitaires (unittest, dont IsolatedAsyncioTestCase)
└── RESULTATS.md      # sorties réelles des démonstrations et des tests
```

Le schéma d'événement commun — `{seq, timestamp, agent_id, task_id, type, op, cost_eur, detail}` — pourra être consommé par `ai-governance-register` et `ai-evaluation-lab`.

### Utilisation

Le cœur fonctionne sans aucune dépendance (Python 3.10+, bibliothèque standard) :

```bash
python data/generate_data.py
python cli.py demo
python cli.py stats
python cli.py dashboard tableau.html
python cli.py journal journal.jsonl
python -m unittest discover -s tests
```

Le scénario de démonstration rejoue une journée de **La Traverse des Brumes**, institution culturelle fictive : six agents, **60 tâches, 241 événements journalisés, 12 demandes de validation** — 9 approuvées et 3 refusées par des personnes nommées —, **5 opérations refusées** par les permissions, **4 incidents** d'outils indisponibles et **3 blocages budgétaires**. Bilan des tâches : 45 terminées, 8 échouées, 4 en attente d'incident, 3 bloquées. Toutes les opérations externes sont simulées.

API HTTP optionnelle :

```bash
pip install -r requirements.txt
uvicorn api:app --reload
```

### Écarts par rapport à la spécification initiale

- L'arborescence du dépôt a été construite localement : la spécification d'origine ne la fournissait pas.
- Le **schéma d'événement commun** annoncé par la spécification n'était pas fourni : il est composé ici et documenté dans `controlroom/model.py`.
- Le scénario produit 241 événements pour 60 tâches, là où la spécification visait environ 300 événements : les volumes d'entités (agents, tâches, validations, blocages, refus, incidents) correspondent exactement à ses cibles, le nombre d'événements dépend de la granularité des étapes.
- L'actualisation du tableau de bord se fait par régénération de la page HTML plutôt que par flux temps réel (SSE) : le démonstrateur reste hors ligne et autonome.

### Limites explicites

Le démonstrateur fonctionne dans un environnement local et contrôlé ; les actions externes sensibles sont simulées. Une suspension empêche de nouvelles opérations sans annuler une action externe déjà engagée. Les budgets applicatifs dépendent de la qualité des informations tarifaires disponibles, et un journal SQLite local reste modifiable par un administrateur : une exploitation critique exige des mécanismes supplémentaires de sécurité, de haute disponibilité et de reprise après sinistre, avec un partenaire DevSecOps. Aucune promesse de disponibilité permanente, d'autonomie illimitée ou de maîtrise absolue des actions externes.

### Applications commerciales

C'est le socle de l'offre **Syntropie Agents** : agents internes spécialisés sous supervision métier, validations humaines, budgets applicatifs et tableaux de bord — les indicateurs suivis sont le coût par opération, le taux d'erreur, les interventions humaines et les incidents. Les budgets de la spécification d'origine sont des estimations à vérifier ; parlons de vos agents : syntropie.art@gmail.com.

---

## English

### What this project demonstrates

Systemic demand #6 in Syntropie's 2027 ranking — **AI agents in production, under supervision** (87/100): giving an organisation the means to visualise, control and interrupt the operations of its AI agents.

It extends the lab's orchestration framework: the framework organises agent execution; this repository provides the independent supervision layer — permissions, budgets, human approvals and traceability.

### Features

An agent registry (role, autonomous operations, operations under approval); an execution journal in a shared event schema, exportable as JSONL; **permission control** — an operation outside an agent's lists is refused *before* execution; **human approval** — a sensitive operation suspends the task until a named person decides, a refusal means non-execution, and a double approval yields a single execution; **budget management** in `Decimal`, blocking any operation that would exceed the agent's ceiling; a **global pause** that prevents any new action; a self-contained HTML dashboard (costs per agent, errors, approvals, incidents); and persistence — states survive restarts, suspended tasks stay suspended, and no sensitive action is ever re-executed automatically.

### Usage

The core runs on the Python standard library alone (Python 3.10+):

```bash
python data/generate_data.py
python cli.py demo
python cli.py stats
python -m unittest discover -s tests   # 9 tests, all passing
```

The demo scenario replays a day at **La Traverse des Brumes**, a fictional cultural institution: six agents, **60 tasks, 241 logged events, 12 approval requests** — 9 approved and 3 refused by named humans —, **5 operations refused** by permissions, **4 incidents** from unavailable tools and **3 budget blocks**. All external operations are simulated. An optional FastAPI layer (`api.py`) exposes the control room over HTTP. See `RESULTATS.md` for the actual outputs.

### Limitations and deviations

The demonstrator runs in a local, controlled environment; sensitive external actions are simulated. A suspension prevents new operations without cancelling an external action already engaged, application budgets depend on the quality of available pricing information, and a local SQLite journal remains editable by an administrator: critical production use requires additional security, high-availability and disaster-recovery mechanisms with a DevSecOps partner. The repository layout was composed locally (the original specification left it blank); the shared event schema it announced was not provided and is defined in `controlroom/model.py`; the scenario produces 241 events for 60 tasks rather than the ~300 targeted — entity volumes (agents, tasks, approvals, blocks, refusals, incidents) match its targets exactly; the dashboard refreshes by regenerating the HTML page rather than via a live SSE stream, keeping the demonstrator offline and self-contained.

### Commercial applications

This is the foundation of the **Syntropie Agents** offer: specialised internal agents under business supervision, human approvals, application budgets and dashboards — tracked by cost per operation, error rate, human interventions and incidents. Contact: syntropie.art@gmail.com · https://syntropie.netlify.app
