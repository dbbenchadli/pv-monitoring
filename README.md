# pv-monitoring

Script Python d'analyse de performance et de diagnostic automatisé d'une centrale solaire photovoltaïque (PV), conçu pour les exploitants et ingénieurs O&M (exploitation et maintenance).

## Contexte
Issu du secteur photovoltaïque, ce projet répond à un enjeu quotidien d'exploitation : transformer des relevés bruts de production et d'irradiation en indicateurs utiles à la décision. Sur le terrain, distinguer rapidement un arrêt complet (panne onduleur ou réseau) d'une baisse progressive (encrassement, ombrage, dégradation) permet de prioriser les interventions et de chiffrer le manque à gagner.

## Ce que fait le script
- Lecture des mesures journalières depuis un fichier CSV.
- Calcul du Performance Ratio (PR) journalier à partir de l'énergie produite et de l'irradiation mesurée.
- Classement automatique de chaque journée selon quatre états : `PANNE` (production nulle malgré une irradiation supérieure à 1 kWh/m²), `PR faible` (PR inférieur au seuil), `OK` (fonctionnement normal) ou `INCONNU` (irradiation manquante).
- Bilan de la période : PR global et PR hors panne, comptage des anomalies, estimation de l'énergie perdue (kWh) et de l'impact financier (€).

## Formule du PR
PR = E / (Pc × H / G_STC)

- E : énergie produite par la centrale (kWh)
- Pc : puissance crête installée (kWc)
- H : irradiation reçue dans le plan des modules (kWh/m²)
- G_STC : éclairement de référence aux conditions standard de test (1 kW/m²)

## Données d'entrée
Fichier `data/mesures_journalieres.csv`, au format des exports de tableur français : séparateur `;` et virgule décimale.

```text
date;production_kwh;irradiation_kwh_m2
2026-07-06;7600,0;5,8
2026-07-07;7291,7;5,5
...
```

## Hypothèses
- Centrale au sol de 1 500 kWc (1,5 MWc), sur un jeu de données simulées représentant une semaine d'été (du 6 au 12 juillet 2026).
- Seuil d'alerte : PR de 0,80. En dessous, la journée est signalée en sous-performance.
- Valorisation : 0,08 €/kWh, ordre de grandeur des prix obtenus en complément de rémunération via les appels d'offres CRE pour cette taille de centrale.

## Structure du projet
```text
pv-monitoring/
├── data/
│   └── mesures_journalieres.csv
├── tests/
├── diagnostic.py
├── requirements.txt
└── README.md
```

## Lancer le script
Aucune bibliothèque externe n'est nécessaire (Python 3 standard). Depuis la racine du projet :

```bash
python3 diagnostic.py
```

## Exemple de sortie
```text
2026-07-06  :  7600.0 PR =  0.87
OK
2026-07-07  :  7291.7 PR =  0.88
OK
2026-07-08  :  0.0 PR =  0.0
PANNE
2026-07-09  :  7929.2 PR =  0.88
OK
2026-07-10  :  7029.2 PR =  0.79
PR faible
2026-07-11  :  8395.8 PR =  0.87
OK
2026-07-12  :  8133.3 PR =  0.87
OK

--- BILAN DE LA SEMAINE ---
Nombre de jours de PANNES :  1
Nombre de jours de PR Faible :  1
Nombre de jours de PR Ok :  5
PR de la semaine : 0.74
PR hors panne :  0.86
Energie totale :  46379.2  kWh
Les jours de PANNE :  ['2026-07-08']

Energie perdue estimée (bonus) :  7902.6  kWh
Impact financier estimé :  632.21  €
```

## Limites connues
- Valeurs illisibles : une cellule vide ou non numérique dans le CSV interrompt le script (gestion prévue).
- Dates non contrôlées : pas de vérification des jours manquants ou en double.
- Pas de temps journalier : le script ne détecte pas les pertes au cours de la journée (par exemple un onduleur arrêté pendant 2 heures à midi).

## Prochaines étapes
- Gestion des valeurs manquantes ou erronées dans le CSV.
- Lecture des exports de datalogger au pas de 15 minutes, avec agrégation journalière.
- Passage à Pandas : calculs sur des tableaux de données plutôt qu'en boucle, et graphiques de suivi (PR et pertes).
- Tests automatiques avec `pytest` sur les fonctions de calcul (`calculer_pr`, `classer_jour`, `calculer_energie_perdue`).