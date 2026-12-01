# Constantes (convention : en MAJUSCULES)
PUISSANCE_CRETE = 36      # kWc
SEUIL_PR = 0.80           # en dessous : performance faible

jours = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
production = [182.4, 175.0, 0.0, 190.3, 168.7, 201.5, 195.2]   # kWh
irradiation = [5.8, 5.5, 6.1, 6.0, 5.9, 6.4, 6.2]              # kWh/m²
PR=[]
Production_hors_panne=[]
irradiation_hors_pannes=[]
jours_panne=[]
nbr_panne = 0
nbr_faible = 0
nbr_ok = 0
for i in range(len(production)) :
    if irradiation[i] >= 0 and PUISSANCE_CRETE > 0 :
        PR.append(round(production[i]/(PUISSANCE_CRETE*irradiation[i]),2))
        print(jours[i]," : ",production[i],"PR = ",PR[i],2)
    if production[i] == 0 and irradiation[i] > 1 :
        print("PANNE")
        jours_panne.append(jours[i])
        nbr_panne=nbr_panne + 1
    elif PR[i] < SEUIL_PR :
        print("PR faible")
        Production_hors_panne.append(production[i])
        irradiation_hors_pannes.append(irradiation[i])
        nbr_faible=nbr_faible + 1
    else :
        print("Ok")
        Production_hors_panne.append(production[i])
        irradiation_hors_pannes.append(irradiation[i])
        nbr_ok = nbr_ok + 1

print("\n--- BILAN DE LA SEMAINE ---")
print("Nombre de jours de PANNES : ", nbr_panne)
print("Nombre de jours de PR Faible : ", nbr_faible)
print("Nombre de jours de PR Ok : ", nbr_ok)
print("PR de la semaine :", round(pr_semaine, 2))
print("PR hors panne :", round(pr_hors_panne, 2))
print("Energie totale : ", round(sum(production), 2), " kWh")
print("Les jours de PANNE : ", jours_panne)
print("Energie perdue estimée (bonus) : ", round(energie_perdue, 2), " kWh")
