# Résultats d'exécution — agent-control-room

Exécutions réelles du 18 décembre 2026 (Python 3.12.3).

## Tests unitaires

```
$ python3 -m unittest discover -s tests
Ran 9 tests in 0.297s
OK
```

9 tests : action autorisée exécutée et journalisée, action non
autorisée refusée avant exécution, validation nécessaire → tâche
suspendue, refus humain → aucune exécution, double approbation → une
seule exécution, budget dépassé → blocage des nouvelles opérations,
pause globale → aucune nouvelle action lancée, redémarrage → états
persistés restaurés sans réexécution automatique des actions
sensibles, outil indisponible → incident enregistré et tâche mise
en attente.

## Scénario de démonstration (60 tâches simulées)

```
$ python3 cli.py demo
Scénario terminé : 60 tâches, 241 événements
  tâches par statut : {'terminee': 45, 'echouee': 8,
                       'en_attente_incident': 4, 'bloquee': 3}
  validations : {'total': 12, 'approuvees': 9, 'refusees': 3,
                 'en_attente': 0}
  refus de permission : 5, blocages budget : 3, incidents : 4
  archive-agent : 45.00 € engagés (plafond 120.00 €)
  research-agent : 44.00 € engagés (plafond 60.00 €)
  relations-agent : 32.00 € engagés (plafond 120.00 €)
  funding-agent : 39.00 € engagés (plafond 80.00 €)
  production-agent : 87.00 € engagés (plafond 200.00 €)
  reporting-agent : 29.00 € engagés (plafond 120.00 €)
```

Les volumes correspondent aux cibles de la spécification : 6 agents,
60 tâches, 12 demandes de validation, 3 dépassements budgétaires
simulés devenus blocages, 5 opérations refusées par les permissions,
4 incidents techniques simulés. Les 8 tâches échouées se décomposent
en 5 refus de permission et 3 refus humains de validation. Le nombre
d'événements (241) dépend de la granularité des étapes du scénario ;
la spécification visait environ 300 événements.

## Exports produits

```
$ python3 cli.py dashboard tableau.html
Tableau de bord écrit : tableau.html

$ python3 cli.py journal journal.jsonl
Journal exporté : journal.jsonl   (241 lignes, schéma d'événement commun)
```
