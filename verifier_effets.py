##########################################################
#  PAVLOV OWO BRIDGE                                     #
#  Pont communautaire Pavlov VR et veste OWO Skin        #
#                                                        #
#  Developpe par kawaziu                                 #
#  github.com/kawaziu/Pavlov-OWO-Bridge                  #
##########################################################

"""
Verifie le fichier effets.json AVANT de lancer le programme : fautes de frappe,
noms de muscles inconnus, valeurs impossibles.

Usage :  python verifier_effets.py [chemin_du_fichier]
         (sans argument, il cherche effets.json dans le dossier courant puis dans owo-pont)
"""
import json
import os
import sys

MUSCLES = {"Pectoral_R", "Pectoral_L", "Abdominal_R", "Abdominal_L", "Arm_R", "Arm_L",
           "Dorsal_R", "Dorsal_L", "Lumbar_R", "Lumbar_L"}
CATALOGUE = {
    "dead", "explosion", "flashbomb", "game_start", "grab-left", "grab-right", "headshot",
    "heartbeat-fast", "heartbeat-normal", "hit-gun", "jump", "landing", "lose",
    "recoil-heavy-left", "recoil-heavy-right", "recoil-pistol-left", "recoil-pistol-right",
    "recoil-rifle-left", "recoil-rifle-right", "recoil-smg-left", "recoil-smg-right",
    "respawn", "slash-knife-left", "slash-knife-right", "win",
}

chemin = sys.argv[1] if len(sys.argv) > 1 else next(
    (c for c in ("effets.json", os.path.join("owo-pont", "effets.json")) if os.path.exists(c)), None)
if not chemin:
    sys.exit("effets.json introuvable. Indiquez son chemin : python verifier_effets.py chemin\\effets.json")

erreurs, avertissements = [], []
try:
    with open(chemin, encoding="utf-8") as f:
        data = json.load(f)
except json.JSONDecodeError as e:
    sys.exit(f"ERREUR de syntaxe dans {chemin} : ligne {e.lineno}, colonne {e.colno} ({e.msg}).\n"
             "Verifiez les virgules, les guillemets et les crochets autour de cette ligne.")

reg = data.get("reglages", {})
if not 0 <= reg.get("gain", 0.6) <= 3:
    avertissements.append("reglages.gain : valeur inhabituelle (attendu entre 0 et 3).")
if not 0 <= reg.get("intensite_max", 80) <= 100:
    erreurs.append("reglages.intensite_max doit etre entre 0 et 100.")

groupes = data.get("groupes", {})
for nom, membres in groupes.items():
    for m in membres:
        if m not in MUSCLES:
            erreurs.append(f"groupes.{nom} : muscle inconnu '{m}'.")

effets = data.get("effets", {})
for nom in sorted(CATALOGUE - set(effets)):
    avertissements.append(f"L'effet '{nom}' de Pavlov n'est pas defini : il ne fera rien.")
for nom in sorted(set(effets) - CATALOGUE):
    avertissements.append(f"L'effet '{nom}' n'existe pas dans le catalogue de Pavlov (faute de frappe ?).")

for nom, etapes in effets.items():
    if not isinstance(etapes, list) or not etapes:
        erreurs.append(f"{nom} : doit etre une liste d'etapes non vide.")
        continue
    for i, e in enumerate(etapes, 1):
        ou = f"{nom}, etape {i}"
        for cle in ("delai", "frequence", "duree", "intensite", "muscles"):
            if cle not in e:
                erreurs.append(f"{ou} : champ '{cle}' manquant.")
        for cle in ("delai", "frequence", "duree", "intensite"):
            if cle in e and not isinstance(e[cle], (int, float)):
                erreurs.append(f"{ou} : '{cle}' doit etre un nombre.")
        if isinstance(e.get("intensite"), (int, float)) and not 0 <= e["intensite"] <= 100:
            erreurs.append(f"{ou} : intensite {e['intensite']} hors de 0 a 100.")
        if isinstance(e.get("duree"), (int, float)) and not 0 < e["duree"] <= 5:
            avertissements.append(f"{ou} : duree {e['duree']} s inhabituelle (attendu entre 0 et 5).")
        if isinstance(e.get("frequence"), (int, float)) and not 1 <= e["frequence"] <= 100:
            avertissements.append(f"{ou} : frequence {e['frequence']} inhabituelle (attendu entre 1 et 100).")
        mus = e.get("muscles", [])
        for m in ([mus] if isinstance(mus, str) else mus):
            if m != "DIRECTION" and m not in groupes and m not in MUSCLES:
                erreurs.append(f"{ou} : muscle ou groupe inconnu '{m}'.")

print(f"Fichier : {chemin}   ({len(effets)} effets)")
for a in avertissements:
    print("  [attention]", a)
for e in erreurs:
    print("  [ERREUR]   ", e)
if erreurs:
    sys.exit(f"\n{len(erreurs)} erreur(s) a corriger avant de lancer le programme.")
print("\nOK : aucune erreur." + (f" ({len(avertissements)} remarque(s) ci-dessus)" if avertissements else ""))