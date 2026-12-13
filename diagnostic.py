"""Diagnostic de performance d'une centrale PV : PR, pannes, pertes en kWh et en €."""

import pandas as pd
import requests

PUISSANCE_CRETE = 893  # kWc, centrale PVDAQ 2107
SEUIL_PR = 0.60  # en dessous : performance faible (PR médian de la centrale ≈ 0,76)
TARIF_EUR_kWh = 0.08  # €/kWh, ordre de grandeur
CHEMIN_PRODUCTION = "data/2107_electrical_data_2025.csv"
CHEMIN_SORTIE = "data/diagnostic_2107.parquet"
FIN_PERIODE = "2025-12-31"  # dernier jour complet (le passage en UTC crée un jour partiel après)
LATITUDE = 38.996306
LONGITUDE = -122.134111
INCLINAISON = 25  # degrés
AZIMUT = 0  # 0 = plein sud (convention Open-Meteo)


def lire_production(chemin):
    """Lit le CSV, met la date UTC en index, garde les puissances AC."""
    df = pd.read_csv(chemin)
    df["measured_on"] = pd.to_datetime(df["measured_on"])
    df = df.set_index("measured_on")
    df.index = df.index.tz_localize("America/Los_Angeles").tz_convert("UTC")
    puissances = df.filter(like="ac_power")
    puissances.columns = puissances.columns.str[:6] + "_kw"
    return puissances


def nettoyer(puissances):
    """Supprime les doublons et calcule le taux de données présentes par jour."""
    puissances = puissances[~puissances.index.duplicated(keep="first")]
    presentes = puissances.resample("D").count().sum(axis=1)
    lignes = puissances.resample("D").size()
    taux = (presentes / (lignes * puissances.shape[1])).rename("taux_donnees")
    return puissances, taux


def production_journaliere(puissances):
    """Énergie de la centrale par jour (kWh), NaN si aucune donnée."""
    energie = puissances * 5 / 60
    centrale = energie.sum(axis=1, min_count=1)
    journalier = centrale.resample("D").sum(min_count=1)
    return journalier.rename("centrale_kwh")


def lire_irradiation(debut, fin):
    """Irradiation journalière (kWh/m²) sur le plan des modules, via Open-Meteo."""
    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "start_date": debut,
        "end_date": fin,
        "hourly": "global_tilted_irradiance",
        "tilt": INCLINAISON,
        "azimuth": AZIMUT,
        "timezone": "GMT",
    }
    reponse = requests.get(
        "https://archive-api.open-meteo.com/v1/archive", params=params, timeout=60
    )
    reponse.raise_for_status()

    irr = pd.DataFrame(reponse.json()["hourly"])
    irr["time"] = pd.to_datetime(irr["time"], utc=True)
    irr = irr.set_index("time")
    irr_kwh = irr["global_tilted_irradiance"] * 1 / 1000
    return irr_kwh.resample("D").sum(min_count=1).rename("irradiation_kwh_m2")


def calculer_pr(production, irradiation, taux):
    """Joint production, irradiation et taux de données, puis calcule le PR par jour."""
    perf = pd.merge(
        production, irradiation, left_index=True, right_index=True, how="left"
    )
    perf = pd.merge(perf, taux, left_index=True, right_index=True, how="left")
    perf["pr"] = perf["centrale_kwh"] / (perf["irradiation_kwh_m2"] * PUISSANCE_CRETE)
    return perf


def attribuer_statut(perf):
    """Classe chaque jour : OK, PR_FAIBLE, IRRADIATION_DOUTEUSE, PANNE,
    DONNEES_INCOMPLETES ou PAS_DE_DONNEES (le dernier statut appliqué l'emporte)."""
    perf["statut"] = "OK"
    perf.loc[perf["pr"] < SEUIL_PR, "statut"] = "PR_FAIBLE"
    perf.loc[perf["pr"] > 1, "statut"] = "IRRADIATION_DOUTEUSE"
    panne = (perf["centrale_kwh"] == 0) & (perf["irradiation_kwh_m2"] > 1)
    perf.loc[panne, "statut"] = "PANNE"
    perf.loc[perf["taux_donnees"] < 0.95, "statut"] = "DONNEES_INCOMPLETES"
    manquant = perf["centrale_kwh"].isna() | perf["irradiation_kwh_m2"].isna()
    perf.loc[manquant, "statut"] = "PAS_DE_DONNEES"
    return perf


def calculer_pertes(perf):
    """Énergie perdue (kWh) et manque à gagner (€) sur les jours PANNE et PR_FAIBLE."""
    ok = perf[perf["statut"] == "OK"]
    pr_ref = ok["centrale_kwh"].sum() / (ok["irradiation_kwh_m2"].sum() * PUISSANCE_CRETE)
    attendu = pr_ref * perf["irradiation_kwh_m2"] * PUISSANCE_CRETE
    concernes = perf["statut"].isin(["PANNE", "PR_FAIBLE"])
    perf["perte_kwh"] = 0.0
    perf.loc[concernes, "perte_kwh"] = (attendu - perf["centrale_kwh"]).clip(lower=0)
    perf["perte_eur"] = perf["perte_kwh"] * TARIF_EUR_kWh
    return perf, pr_ref


def main():
    """Lance le diagnostic complet, écrit le Parquet et affiche le bilan."""
    if PUISSANCE_CRETE <= 0:
        raise ValueError("PUISSANCE_CRETE doit être positive")

    puissances = lire_production(CHEMIN_PRODUCTION)
    puissances, taux = nettoyer(puissances)
    production = production_journaliere(puissances)
    production = production.loc[:FIN_PERIODE]

    debut = production.index.min().strftime("%Y-%m-%d")
    fin = production.index.max().strftime("%Y-%m-%d")
    irradiation = lire_irradiation(debut, fin)
    if irradiation.sum() == 0:
        raise ValueError("Irradiation nulle sur toute la période")

    perf = calculer_pr(production, irradiation, taux)
    perf = attribuer_statut(perf)
    perf, pr_ref = calculer_pertes(perf)

    perf.to_parquet(CHEMIN_SORTIE)

    print("--- BILAN ---")
    print(perf["statut"].value_counts())
    print("PR de référence (jours OK) :", round(pr_ref, 2))
    print("Énergie perdue :", round(perf["perte_kwh"].sum()), "kWh")
    print("Manque à gagner :", round(perf["perte_eur"].sum()), "€")
    print("Résultat écrit dans :", CHEMIN_SORTIE)


if __name__ == "__main__":
    main()
