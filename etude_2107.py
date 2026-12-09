# %% Lecture du fichier
import pandas as pd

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
depuis_csv = pd.read_csv("data/energie_journaliere_2107.csv")
pd.read_csv("data/energie_journaliere_2107.csv", parse_dates=["measured_on"])
depuis_csv.dtypes
# %%
