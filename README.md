# pv-monitoring

Pipeline Python d'analyse de performance et de diagnostic automatisé d'une centrale photovoltaïque (PV), sur **données réelles**, conçu pour les exploitants et ingénieurs O&M (exploitation et maintenance).

## Contexte
Issu du secteur photovoltaïque, ce projet répond à un enjeu quotidien d'exploitation : transformer des relevés bruts de production et d'irradiation en indicateurs utiles à la décision. Sur le terrain, distinguer rapidement un arrêt complet (panne onduleur ou réseau) d'une baisse de performance, et écarter les jours où les données ne sont pas fiables, permet de prioriser les interventions et de chiffrer le manque à gagner.

## Les données

| Source | Contenu | Accès |
| --- | --- | --- |
| **NREL PVDAQ, système 2107** (Arbuckle, Californie, 893 kWc, 24 onduleurs) | puissance AC de chaque onduleur, pas de 5 min, février 2024 → décembre 2025 | [OEDI, dossier 2107](https://data.openei.org/s3_viewer?bucket=oedi-data-lake&prefix=pvdaq%2F2023-solar-data-prize%2F2107_OEDI%2F) |
| **Open-Meteo** (API d'archives) | irradiation horaire sur le plan des modules (25°, plein sud) | appelée par le programme |

Les fichiers de données ne sont pas versionnés : télécharger `2107_electrical_data_2025.csv` depuis OEDI et le placer dans `data/`.

## Ce que fait le programme

```text
CSV production ──► lecture ──► nettoyage ──► énergie / jour ─┐
                                                              ├─► PR ──► statut ──► pertes ──► Parquet + bilan
API Open-Meteo ──────────────────────► irradiation / jour ───┘
```

1. **Lecture** : heures locales de Californie converties en UTC, 24 colonnes de puissance AC.
2. **Nettoyage** : suppression des horodatages en double, taux de données présentes par jour.
3. **Énergie** : kW × 5/60 h, somme des 24 onduleurs, puis par jour.
4. **Irradiation** : appel de l'API, W/m² → kWh/m² par jour.
5. **PR** de chaque jour (formule ci-dessous).
6. **Statut** de chaque jour :

| Statut | Règle |
| --- | --- |
| `OK` | fonctionnement normal |
| `PR_FAIBLE` | PR inférieur à 0,60 |
| `PANNE` | production nulle alors que l'irradiation dépasse 1 kWh/m² |
| `IRRADIATION_DOUTEUSE` | PR supérieur à 1, impossible : irradiation modélisée sous-estimée |
| `DONNEES_INCOMPLETES` | moins de 95 % des valeurs attendues ce jour-là |
| `PAS_DE_DONNEES` | production ou irradiation absente |

7. **Pertes** : PR de référence calculé sur les jours `OK`, puis énergie attendue − énergie réelle sur les jours `PANNE` et `PR_FAIBLE`, en kWh et en €.

## Formule du PR
PR = E / (Pc × H / G_STC)

- E : énergie produite par la centrale (kWh)
- Pc : puissance crête installée (kWc)
- H : irradiation reçue dans le plan des modules (kWh/m²)
- G_STC : éclairement de référence aux conditions standard de test (1 kW/m²)

## Hypothèses
- Seuil d'alerte : PR de 0,60, adapté à cette centrale (PR médian ≈ 0,76).
- Un jour est jugé complet au-delà de 95 % de valeurs présentes.
- Valorisation indicative : 0,08 €/kWh.

## Lancer le projet

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python diagnostic.py
```

Le résultat est écrit dans `data/diagnostic_2107.parquet` (une ligne par jour) et un bilan s'affiche dans le terminal.

## Exemple de résultat
Exécution du 13 décembre 2026, sur 700 jours :

```text
--- BILAN ---
statut
OK                      566
DONNEES_INCOMPLETES      56
PR_FAIBLE                43
IRRADIATION_DOUTEUSE     35
PANNE                     1
PR de référence (jours OK) : 0.77
Énergie perdue : 52630 kWh
Manque à gagner : 4210 €
```

Le jour `PANNE` est le 18 octobre 2024 : production nulle sur toute la centrale alors que les 24 onduleurs transmettaient leurs mesures (taux de données de 100 %) : un arrêt réel, pas un trou de données.

## Structure du projet
```text
pv-monitoring/
├── data/              données locales, non versionnées
├── tests/
├── diagnostic.py      programme principal (fonctions + main)
├── etude_2107.py      exploration des données (cellules Jupyter)
├── requirements.txt
└── README.md
```

## Choix techniques
- **Pandas** pour la lecture, le nettoyage et les calculs, sans boucle ; **Parquet** en sortie (compressé, garde les types, lisible directement en SQL).
- **Tout en UTC** avant de joindre deux sources, pour éviter les décalages horaires.
- **Les données douteuses sont marquées, jamais supprimées en silence** : chaque jour garde un statut qui explique pourquoi il est écarté.
- **Une fonction par étape**, avec les paramètres regroupés en haut du fichier : changer de centrale ne demande de modifier que les constantes.

## Limites connues
- L'irradiation vient d'un **modèle** (Open-Meteo), pas d'un capteur sur site : elle est moins fiable les jours nuageux.
- Les jours sont découpés en **UTC** : chaque journée locale de Californie est coupée en deux.
- Le diagnostic porte sur **la centrale entière** : la panne d'un seul onduleur sur 24 (environ 4 % de production) ne fait pas passer le PR sous le seuil.

## Prochaines étapes
- Diagnostic **par onduleur**, par comparaison à la médiane des autres.
- Écarter les jours de très faible irradiation, où le modèle est le moins fiable.
- Requêtes **SQL** (DuckDB) sur le Parquet de sortie.
- Tests automatiques avec `pytest` sur les fonctions de calcul, et intégration continue.