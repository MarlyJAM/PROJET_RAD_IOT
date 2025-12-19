import csv
import re

input_file = 'WigleWifi_20251219152054.csv'
output_file = 'Wigle_WiFi_Final2.csv'

# CONFIGURATION DU FILTRE RSSI
# Plus la valeur est proche de 0, plus le signal est fort.
# -70 est excellent, -85 est correct, -95 est très médiocre.
RSSI_THRESHOLD = -85 

def est_un_telephone(mac, ssid):
    # Filtre par adresse MAC aléatoire (2ème caractère : 2, 6, A, E)
    if len(mac) > 1:
        deuxieme_carac = mac[1].lower()
        if deuxieme_carac in ['2', '6', 'a', 'e']:
            return True
            
    # Filtre par mots-clés dans le nom du réseau
    mobiles_keywords = r'iPhone|Android|Galaxy|Pixel|Huawei|Honor|Redmi|OPPO|Hotspot|S2[0-4]|Note\s\d+'
    if re.search(mobiles_keywords, str(ssid), re.IGNORECASE):
        return True
    return False

def filtrer_donnees():
    compteur_total = 0
    compteur_conserve = 0
    suppr_type = 0
    suppr_mobile = 0
    suppr_rssi = 0

    with open(input_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    data_lines = lines[2:] # On saute les 2 lignes d'en-tête
    resultats = []

    for line in data_lines:
        compteur_total += 1
        columns = line.strip().split(',')
        
        if len(columns) >= 14:
            mac = columns[0]
            ssid = columns[1]
            try:
                rssi = int(columns[6])
            except ValueError:
                rssi = -100 # Valeur par défaut si erreur
            type_reseau = columns[13]

            # 1. Filtre TYPE
            if type_reseau != 'WIFI':
                suppr_type += 1
                continue

            # 2. Filtre TELEPHONES
            if est_un_telephone(mac, ssid):
                suppr_mobile += 1
                continue

            # 3. Filtre RSSI (Qualité du point)
            if rssi < RSSI_THRESHOLD:
                suppr_rssi += 1
                continue

            # Si toutes les conditions sont remplies
            resultats.append(line)
            compteur_conserve += 1

    # Écriture du fichier final
    with open(output_file, 'w', encoding='utf-8') as f:
        f.writelines(resultats)

    print(f"--- RAPPORT DE FILTRAGE ---")
    print(f"Total lignes traitées       : {compteur_total}")
    print(f"Points WIFI fixes conservés : {compteur_conserve}")
    print(f"Supprimés (Non-WIFI)        : {suppr_type}")
    print(f"Supprimés (Téléphones)      : {suppr_mobile}")
    print(f"Supprimés (Signal trop faible < {RSSI_THRESHOLD}dBm) : {suppr_rssi}")
    print(f"---------------------------")
    print(f"Fichier prêt : {output_file}")

if __name__ == "__main__":
    filtrer_donnees()