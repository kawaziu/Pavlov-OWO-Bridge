# Pavlov OWO Bridge

**[English](#english)** | **[Français](#français)**

> Unofficial community project, not affiliated with Vankrupt Games, OWO or bHaptics. It does not modify any Pavlov file. Use at your own risk.
>
> Projet communautaire non officiel, non affilié à Vankrupt Games, OWO ni bHaptics. Il ne modifie aucun fichier de Pavlov. Utilisation à vos risques.
https://www.youtube.com/watch?v=BmFhVrbnwlA&t=1s
---

# English

Makes the **OWO Skin** vest react to **Pavlov VR** (Steam, PC): weapon recoil, directional gunshot hits, headshots, explosions, flashbangs, melee, jumps and landings, heartbeat, death and more. Every effect can be tuned in a plain text file.

## How it works

Pavlov already sends its haptic events to **bHaptics Player** through a local connection on your PC. This project sits **between the two**: it forwards every message to the real bHaptics Player (which handles the authentication) and copies the effects to a small C# program that drives your vest through the official OWO SDK.

```
Pavlov  ->  pont_bhaptics.py  ->  bHaptics Player (required, even without a bHaptics vest)
                  |
                  v  (UDP, local only)
            owo-pont (C#)  ->  MyOWO app  ->  OWO Skin vest
```

Nothing is injected into the game and no game file is changed.

## Requirements

- Windows and Pavlov VR (Steam)
- [bHaptics Player](https://www.bhaptics.com/) installed (free, a bHaptics vest is **not** needed)
- The **MyOWO** app, with your vest connected and **calibrated**
- [Python 3](https://www.python.org/downloads/) (tick "Add Python to PATH")
- [.NET 8 SDK](https://dotnet.microsoft.com/download)

## Installation

1. Install the requirements above.
2. Download this project (green **Code** button, then **Download ZIP**) and unzip it.
3. That's it. On first launch, `lancer_pavlov_owo.bat` installs the missing Python modules (`websockets`, `cryptography`) by itself, and `dotnet run` downloads the OWO SDK.

If the automatic installation fails, run `pip install -r requirements.txt` manually.

## Usage

Double-click **`lancer_pavlov_owo.bat`**. It offers updates, installs missing modules, checks that bHaptics Player is running, reminds you to open MyOWO, starts the OWO program and the bridge, then launches Pavlov through Steam.

To stop: close Pavlov, then run `arreter_pavlov_owo.bat`.

**Order matters:** the bridge must be running **before** Pavlov, and bHaptics Player must already be open.

Set `LANCER_PAVLOV=0` at the top of the launcher if you prefer to start Pavlov yourself.

## Tuning the effects: `owo-pont/effets.json`

Each of Pavlov's 25 haptic events is a list of steps with a delay, a frequency, a duration, an intensity (0 to 100) and the muscles to target. Edit the file with Notepad and save: the program reloads it by itself, no restart needed. A detailed guide is in the `_aide` field of the file.

- Real intensity = effect intensity x `reglages.gain` (capped by `intensite_max`).
- Left and right swapped on hits? Set `angle_positif_vers_droite` to `false`.
- Check your changes with `python verifier_effets.py`.

## Testing without playing

```
python envoyer_test.py explosion
python envoyer_test.py hit-gun 90
```

The second command simulates a hit from the side (0 = front, 90 and 270 = sides, 180 = back). The OWO program must be running.

## Updates

On launch, `mise_a_jour.py` compares the local `VERSION` file with the one in this repository and **asks** before installing anything. Your `effets.json` is never overwritten: if the new version ships different settings, they are saved next to yours as `effets.nouveau.json`. Replaced files are backed up in `sauvegarde_maj/`.

## Troubleshooting

- **Nothing is felt:** redo the vest calibration in MyOWO. This is the most common cause.
- **"Installation failed":** check your internet connection and relaunch, or run `pip install -r requirements.txt`.
- **"Unable to listen" (bridge):** an old bridge is still running. Close it (Ctrl+C) or use `arreter_pavlov_owo.bat`.
- **The bridge shows nothing when Pavlov starts:** start the bridge before the game, with bHaptics Player already open.
- **Debugging:** `python pont_bhaptics.py --journal` records all messages in `journal.jsonl`. This file contains application identifiers and grows quickly, so never share it.

## Known limitations

- Tested on a single setup. An update of Pavlov or bHaptics Player may break the bridge.
- The heartbeat rhythm is an estimate.
- In MyOWO the game appears as "Unknown Game", because no OWO game ID has been issued for this project yet.

## Credits and license

Developed by **kawaziu**. Released under the **MIT license** (see `LICENSE`). The OWO SDK is downloaded separately and is subject to OWO's own terms.

---

# Français

Fait réagir la veste **OWO Skin** dans **Pavlov VR** (Steam, PC) : recul des armes, impacts de balles localisés, headshots, explosions, flashbangs, corps-à-corps, sauts et réceptions, battements de coeur, mort, et plus encore. Chaque effet se règle dans un simple fichier texte.

## Comment ça marche

Pavlov envoie déjà ses effets haptiques à **bHaptics Player** par une connexion locale sur votre PC. Ce projet se place **entre les deux** : il transmet chaque message au vrai bHaptics Player (qui gère l'authentification) et copie les effets vers un petit programme C# qui pilote votre veste avec le SDK officiel OWO.

```
Pavlov  ->  pont_bhaptics.py  ->  bHaptics Player (nécessaire, même sans veste bHaptics)
                  |
                  v  (UDP, local uniquement)
            owo-pont (C#)  ->  application MyOWO  ->  veste OWO Skin
```

Rien n'est injecté dans le jeu et aucun fichier du jeu n'est modifié.

## Prérequis

- Windows et Pavlov VR (Steam)
- [bHaptics Player](https://www.bhaptics.com/) installé (gratuit, une veste bHaptics n'est **pas** nécessaire)
- L'application **MyOWO**, avec la veste connectée et **calibrée**
- [Python 3](https://www.python.org/downloads/) (cocher « Add Python to PATH »)
- [SDK .NET 8](https://dotnet.microsoft.com/download)

## Installation

1. Installez les prérequis ci-dessus.
2. Téléchargez le projet (bouton vert **Code**, puis **Download ZIP**) et dézippez-le.
3. C'est tout. Au premier lancement, `lancer_pavlov_owo.bat` installe tout seul les modules Python manquants (`websockets`, `cryptography`), et `dotnet run` télécharge le SDK OWO.

Si l'installation automatique échoue, faites-la à la main : `pip install -r requirements.txt`.

## Utilisation

Double-cliquez sur **`lancer_pavlov_owo.bat`**. Il propose les mises à jour, installe les modules manquants, vérifie que bHaptics Player tourne, vous rappelle d'ouvrir MyOWO, démarre le programme OWO et le pont, puis lance Pavlov via Steam.

Pour arrêter : fermez Pavlov, puis lancez `arreter_pavlov_owo.bat`.

**L'ordre compte :** le pont doit être lancé **avant** Pavlov, et bHaptics Player doit déjà être ouvert.

Mettez `LANCER_PAVLOV=0` en haut du lanceur si vous préférez démarrer Pavlov vous-même.

## Régler les effets : `owo-pont/effets.json`

Chacun des 25 événements haptiques de Pavlov est une liste d'étapes : délai, fréquence, durée, intensité (0 à 100) et muscles visés. Modifiez le fichier avec le Bloc-notes et enregistrez : le programme le recharge tout seul, sans redémarrage. Un guide détaillé se trouve dans le champ `_aide` du fichier.

- Intensité réelle = intensité de l'effet x `reglages.gain` (plafonnée par `intensite_max`).
- Gauche et droite inversés sur les impacts ? Mettez `angle_positif_vers_droite` à `false`.
- Vérifiez vos modifications avec `python verifier_effets.py`.

## Tester sans jouer

```
python envoyer_test.py explosion
python envoyer_test.py hit-gun 90
```

La deuxième commande simule un impact venant d'un côté (0 = face, 90 et 270 = côtés, 180 = dos). Le programme OWO doit être lancé.

## Mises à jour

Au lancement, `mise_a_jour.py` compare le fichier `VERSION` local avec celui de ce dépôt et **demande** avant d'installer quoi que ce soit. Votre `effets.json` n'est jamais écrasé : si la nouvelle version propose d'autres réglages, ils sont déposés à côté du vôtre sous le nom `effets.nouveau.json`. Les fichiers remplacés sont sauvegardés dans `sauvegarde_maj/`.

## Problèmes fréquents

- **Rien n'est ressenti :** refaites la calibration de la veste dans MyOWO. C'est la cause la plus courante.
- **« L'installation a échoué » :** vérifiez votre connexion internet puis relancez, ou lancez `pip install -r requirements.txt`.
- **« Impossible d'écouter » (pont) :** un ancien pont tourne encore. Fermez-le (Ctrl+C) ou utilisez `arreter_pavlov_owo.bat`.
- **Le pont n'affiche rien quand Pavlov démarre :** lancez le pont avant le jeu, avec bHaptics Player déjà ouvert.
- **Dépannage :** `python pont_bhaptics.py --journal` enregistre tous les messages dans `journal.jsonl`. Ce fichier contient des identifiants d'application et grossit vite : ne le partagez jamais.

## Limites connues

- Testé sur une seule configuration. Une mise à jour de Pavlov ou de bHaptics Player peut casser le pont.
- Le rythme des battements de coeur est une estimation.
- Dans MyOWO, le jeu apparaît comme « Unknown Game », car aucun identifiant de jeu OWO n'a encore été attribué à ce projet.

## Crédits et licence

Développé par **kawaziu**. Publié sous **licence MIT** (voir `LICENSE`). Le SDK OWO est téléchargé séparément et reste soumis aux conditions d'OWO.
