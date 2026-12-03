"""Diagnostic de performance d'une centrale PV : PR, pannes, pertes en kWh et en €."""

import csv

PUISSANCE_CRETE = 1500  # kWc
SEUIL_PR = 0.80  # en dessous : performance faible
G_STC = 1  # kW/m², éclairement de référence STC
TARIF_EUR_kWh = 0.08  # €/kWh, ordre de grandeur des appels d'offres CRE
CHEMIN_MESURES = "data/mesures_journalieres.csv"


def convertir_mesure(texte):
    """Convertit un texte à virgule décimale en nombre, ou None si illisible."""
    try:
        texte = texte.replace(",", ".")
        valeur = float(texte)
    except ValueError:
        valeur = None
    return valeur


def lire_mesures(chemin):
    """Lit le CSV journalier et renvoie les dates, productions et irradiations."""
    dates = []
    production = []
    irradiation = []
    with open(chemin, encoding="utf-8") as fichier:
        lecteur = csv.DictReader(fichier, delimiter=";")
        for ligne in lecteur:
            dates.append(ligne["date"])
            production.append(convertir_mesure(ligne["production_kwh"]))
            irradiation.append(convertir_mesure(ligne["irradiation_kwh_m2"]))
    return dates, production, irradiation


def calculer_pr(energie_kWh, irradiation_kWh_m2, puissance_crete_kWc):
    """Renvoie le Performance Ratio, ou None si l'irradiation est nulle."""
    if irradiation_kWh_m2 <= 0:
        return None
    pr = G_STC * energie_kWh / (irradiation_kWh_m2 * puissance_crete_kWc)
    return pr


def classer_jour(production_kWh, irradiation_kWh_m2, pr, seuil_pr):
    """Renvoie l'état du jour : PANNE, PR faible, OK ou INCONNU."""
    if pr is None:
        return "INCONNU"
    if production_kWh == 0 and irradiation_kWh_m2 > 1:
        return "PANNE"
    elif pr < seuil_pr:
        return "PR faible"
    else:
        return "OK"


def calculer_energie_perdue(pr_hors_panne, irradiation_panne, puissance_crete_kWc):
    """Renvoie l'énergie perdue (kWh) pendant les jours de panne, ou None."""
    if pr_hors_panne is None:
        return None
    energie_perdue = pr_hors_panne * puissance_crete_kWc * irradiation_panne / G_STC
    return energie_perdue


def calculer_impact_euros(energie_kWh, tarif_eur_kWh):
    """Renvoie la perte financière (€) liée à l'énergie perdue, ou None."""
    if energie_kWh is None:
        return None
    prix = energie_kWh * tarif_eur_kWh
    return prix


jours, production, irradiation = lire_mesures(CHEMIN_MESURES)
PR = []
production_hors_panne = []
irradiation_hors_panne = []
jours_panne = []
nbr_panne = 0
nbr_faible = 0
nbr_ok = 0

if PUISSANCE_CRETE <= 0:
    raise ValueError("PUISSANCE_CRETE doit être positive")
if sum(irradiation) == 0:
    raise ValueError("Irradiation nulle sur toute la période")

for i in range(len(production)):
    if irradiation[i] > 0:
        PR.append(calculer_pr(production[i], irradiation[i], PUISSANCE_CRETE))
        print(jours[i], " : ", production[i], "PR = ", round(PR[i], 2))
        etat = classer_jour(production[i], irradiation[i], PR[i], SEUIL_PR)
        print(etat)
        if etat == "PANNE":
            jours_panne.append(jours[i])
            nbr_panne = nbr_panne + 1
        elif etat == "PR faible":
            production_hors_panne.append(production[i])
            irradiation_hors_panne.append(irradiation[i])
            nbr_faible = nbr_faible + 1
        else:
            production_hors_panne.append(production[i])
            irradiation_hors_panne.append(irradiation[i])
            nbr_ok = nbr_ok + 1
    else:
        PR.append(None)
        print(jours[i], " : irradiation manquante, PR inconnu")

print("\n--- BILAN DE LA SEMAINE ---")
print("Nombre de jours de PANNES : ", nbr_panne)
print("Nombre de jours de PR Faible : ", nbr_faible)
print("Nombre de jours de PR Ok : ", nbr_ok)

pr_semaine = calculer_pr(sum(production), sum(irradiation), PUISSANCE_CRETE)
print("PR de la semaine :", round(pr_semaine, 2))

pr_hors_panne = None
energie_perdue = None

if sum(irradiation_hors_panne) > 0:
    pr_hors_panne = calculer_pr(
        sum(production_hors_panne), sum(irradiation_hors_panne), PUISSANCE_CRETE
    )
    print("PR hors panne : ", round(pr_hors_panne, 2))
else:
    print("PR hors panne : non calculable")

print("Energie totale : ", round(sum(production), 2), " kWh")
print("Les jours de PANNE : ", jours_panne)

irradiation_panne = sum(irradiation) - sum(irradiation_hors_panne)
energie_perdue = calculer_energie_perdue(
    pr_hors_panne, irradiation_panne, PUISSANCE_CRETE
)

if energie_perdue is not None:
    print("\nEnergie perdue estimée (bonus) : ", round(energie_perdue, 2), " kWh")
    print(
        "Impact financier estimé : ",
        round(calculer_impact_euros(energie_perdue, TARIF_EUR_kWh), 2),
        " €",
    )
else:
    print("Energie perdue estimée (bonus) : non calculable")
    print("Impact financier estimé : non calculable")
