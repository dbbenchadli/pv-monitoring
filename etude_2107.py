# %% Lecture du fichier
import pandas as pd
import numpy as np

df = pd.read_csv("data/2107_electrical_data_2025.csv")

# %% Date : texte -> vraie date, puis en index
df["measured_on"] = pd.to_datetime(df["measured_on"])
df = df.set_index("measured_on")
df.shape

# %% Aperçu
df.head()

# %% Types des colonnes
df.dtypes

# %% Puissances AC uniquement, noms courts avec l'unité
puissances = df.filter(like="ac_power")
puissances.columns = puissances.columns.str[:6] + "_kw"
puissances.head()

# %% Statistiques
puissances.describe()

# %% Trous par onduleur, du plus grand au plus petit
trous = puissances.isna().sum()
trous.sort_values(ascending=False)

# %% Trous en pourcentage
(trous / len(puissances) * 100).round(1).sort_values(ascending=False)

# %% Énergie sur 5 min : kW x 5/60 h = kWh
energie = puissances * 5 / 60
energie.columns = energie.columns.str.replace("_kw", "_kwh")
energie.head()

# %% Énergie par jour et par onduleur
journalier = energie.resample("D").sum()
journalier.shape

# %% Énergie totale par onduleur sur la période
journalier.sum().sort_values()

# %% Meilleure journée de chaque onduleur : date et valeur
records = pd.DataFrame({
    "date": journalier.idxmax(),
    "energie_kwh": journalier.max().round(1),
})
records.sort_values("energie_kwh", ascending=False)

# %% Production de toute la centrale, jour par jour
centrale = journalier.sum(axis=1)
centrale.head()

# %% Meilleure journée de la centrale
centrale.idxmax(), centrale.max().round(0)

# %% Énergie par mois : inv_01 (sain) contre inv_14 (suspect)
mensuel = journalier.resample("MS").sum()
mensuel[["inv_01_kwh", "inv_14_kwh"]].round(0)

# %%
long = journalier.reset_index().melt(
    id_vars="measured_on",
    var_name="onduleur",
    value_name="energie_kwh",
)
long.head()

# %%
long.shape

# %%
long.to_parquet("data/energie_journaliere_2107.parquet", index=False)
long.to_csv("data/energie_journaliere_2107.csv", index=False)

# %%
depuis_parquet = pd.read_parquet("data/energie_journaliere_2107.parquet")
depuis_parquet.dtypes

# %%
depuis_csv = pd.read_csv("data/energie_journaliere_2107.csv", parse_dates=["measured_on"])
depuis_csv.dtypes


# %% Filtre 1 : mesures d'inv_01 au-dessus de 30 kW
masque = puissances["inv_01_kw"] > 30
len(puissances[masque])

# %% Filtre 2 : inv_01 > 25 kW ET inv_14 à 0
filtre = puissances[(puissances["inv_01_kw"] > 25) & ( ["inv_14_kw"] == 0 )]
len(filtre)

# %% Filtre 3 : inv_01 entre 10 et 20 kW
puissances["inv_01_kw"].between(10, 20).sum()

# %% Condition A seule
(puissances["inv_01_kw"] > 25).sum()

# %% Condition B seule
(puissances["inv_14_kw"] == 0).sum()

# %% A ET B
((puissances["inv_01_kw"] > 25) & (puissances["inv_14_kw"] == 0)).sum()

# %%
journalier_strict = energie.resample("D").sum(min_count=1)
journalier_strict.isna().sum()

# %% Combien de dates en double ?
df.index.duplicated().sum()

# %% Les voir
df[df.index.duplicated(keep=False)].iloc[:, :3]

# %% Avant
df.index[:3]

# %% Déclarer puis convertir
df.index = df.index.tz_localize("America/Los_Angeles").tz_convert("UTC")
df.index[:3]

# %% Météo : lecture, date UTC en index
meteo = pd.read_csv("data/2107_environment_15m_data_2025.csv")
meteo["utc_measured_on"] = pd.to_datetime(meteo["utc_measured_on"], utc=True)
meteo = meteo.set_index("utc_measured_on")
meteo.head()

# %% Conversion °F -> °C
meteo["temperature_c"] = (meteo["ambient_temperature_o_149575"] - 32) / 1.8
meteo["temperature_c"].head()

# %% Température moyenne par jour
meteo_j = meteo["temperature_c"].resample("D").mean()
meteo_j.head()


# %% Production de la centrale par jour (UTC)
centrale_j = (df.filter(like="ac_power") * 5 / 60).sum(axis=1).resample("D").sum(min_count=1)
centrale_j.head()

# %%
jointure = pd.merge(centrale_j.rename("centrale_kwh"), meteo_j, left_index=True, right_index=True, how="left")
jointure.head()


# %% 1. Médiane des 24 onduleurs, pour chaque jour
mediane = journalier_strict.median(axis=1)
mediane

# %% 2. Chaque onduleur divisé par la médiane du jour
ratio = journalier_strict.div(mediane, axis=0)
ratio

# %% 3. Nombre de jours sous 50 % de la médiane, par onduleur
(ratio < 0.5).sum().sort_values(ascending=False)

# %% Appel de l'API Open-Meteo (archives)
import requests

url = "https://archive-api.open-meteo.com/v1/archive"
params = {
    "latitude": 38.996306,
    "longitude": -122.134111,
    "start_date": "2024-02-01",
    "end_date": "2025-12-31",
    "hourly": "global_tilted_irradiance",
    "tilt": 25,
    "azimuth": 0,
    "timezone": "GMT",
}
reponse = requests.get(url, params=params, timeout=60)
reponse.status_code

# %% JSON -> tableau
donnees = reponse.json()
irr = pd.DataFrame(donnees["hourly"])
irr.head()

# %%
irr["time"] = pd.to_datetime(irr["time"], utc=True)
irr = irr.set_index("time")
irr.shape

# %%
irr["irradiation_kwh_m2"] = irr["global_tilted_irradiance"] * 1 / 1000
irr.head()

# %%
irr_j = irr.resample("D").sum()
irr_j.head()

# %% Ajout de l'irradiation à la jointure
perf = pd.merge(jointure, irr_j["irradiation_kwh_m2"], left_index=True, right_index=True, how="left")

# %% PR par jour
perf["pr"] = perf["centrale_kwh"] / (perf["irradiation_kwh_m2"] * 893)
perf.head()

# %%
perf["pr"] = perf["centrale_kwh"] / (perf["irradiation_kwh_m2"] * 893)
perf
# %%

# %%
perf.describe()

# %%
perf.isna().sum()


# %% Jours avec un PR impossible (> 1)
perf[perf["pr"] > 1]

# %% Supprimer le jour partiel du 1er janvier 2026
perf = perf.loc[:"2025-12-31"]
perf.shape

# %% Statut de chaque jour
perf["statut"] = "OK"
perf.loc[perf["pr"] < 0.6, "statut"] = "PR_FAIBLE"
perf.loc[perf["pr"] > 1, "statut"] = "IRRADIATION_DOUTEUSE"
perf.loc[perf["centrale_kwh"] == 0, "statut"] = "PAS_DE_DONNEES"

# %% Combien de jours par statut ?
perf["statut"].value_counts()
# %%
resultat = pd.read_parquet("data/diagnostic_2107.parquet").query("statut == 'PANNE'")
resultat
# %%
