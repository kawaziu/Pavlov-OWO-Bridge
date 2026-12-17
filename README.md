# Pavlov OWO Bridge

**EN:** Unofficial community bridge that makes the **OWO Skin** vest react to **Pavlov VR** (Steam, PC). It listens to the haptic events Pavlov already sends for bHaptics and translates them into OWO sensations (recoil, directional gunshot hits, explosions, melee, falls, heartbeat...). Effects are fully editable in `effets.json`. French documentation below.

**FR :** Pont communautaire **non officiel** qui fait réagir la veste **OWO Skin** dans **Pavlov VR** (Steam, PC) : recul des armes, impacts de balles localisés, explosions, corps-à-corps, chutes, battements de coeur, mort...

> Projet non affilié à Vankrupt Games, OWO ou bHaptics. Il ne modifie aucun fichier de Pavlov. Utilisation à vos risques.

## Comment ça marche

Pavlov envoie déjà ses effets à **bHaptics Player** (connexion locale). Le pont se place entre les deux : il laisse passer les messages vers le vrai Player (qui gère l'authentification) et en recopie les effets vers un petit programme C# qui pilote votre veste via le SDK officiel OWO.

```
Pavlov  ->  pont_bhaptics.py  ->  bHaptics Player (nécessaire, même sans veste bHaptics)
                  |
                  v  (UDP, local)
            owo-pont (C#)  ->  application MyOWO  ->  veste OWO Skin
```

## Prérequis

- Windows, Pavlov VR (Steam)
- [bHaptics Player](https://www.bhaptics.com/) installé (gratuit, une veste bHaptics n'est pas nécessaire)
- Application **MyOWO** avec la veste connectée et **calibrée**
- [Python 3](https://www.python.org/downloads/) (cocher « Add Python to PATH »)
- [SDK .NET 8](https://dotnet.microsoft.com/download)

## Installation

1. Installez les prérequis ci-dessus (Python, .NET 8, bHaptics Player, MyOWO).
2. Téléchargez le projet (bouton vert **Code** > **Download ZIP**) et dézippez-le.
3. C'est tout : au premier lancement, `lancer_pavlov_owo.bat` installe tout seul les modules Python manquants (`websockets`, `cryptography`), et `dotnet run` télécharge le SDK OWO.

Si l'installation automatique échoue, faites-la à la main : `pip install -r requirements.txt`.

## Utilisation

Double-cliquez sur **`lancer_pavlov_owo.bat`**. Il propose les mises à jour, installe les modules manquants, vérifie que bHaptics Player tourne, vous rappelle d'ouvrir MyOWO, démarre le programme OWO et le pont, puis lance Pavlov. Pour arrêter : fermez Pavlov, puis lancez `arreter_pavlov_owo.bat`.

L'ordre compte : le pont doit être lancé **avant** Pavlov.

## Régler les effets : `owo-pont/effets.json`

Chaque effet de Pavlov (25 au total) est une liste d'étapes : délai, fréquence, durée, intensité (0 à 100) et muscles visés. Modifiez le fichier avec le Bloc-notes et enregistrez : le programme le recharge tout seul, sans relancer. Un mode d'emploi détaillé est dans le champ `_aide` du fichier. Pour vérifier vos modifications : `python verifier_effets.py`.

L'intensité réelle = intensité de l'effet x `reglages.gain` (plafonnée par `intensite_max`).

## Tester sans jouer

- `python envoyer_test.py explosion` : envoie un effet seul (`hit-gun 90` pour un impact latéral)
- `python tester_tous.py` : envoie tous les effets un par un

## Mises à jour

Au lancement, `mise_a_jour.py` compare `VERSION` avec celle du dépôt et **propose** l'installation (O/N). Vos réglages (`effets.json`) ne sont jamais écrasés : une éventuelle nouvelle version est déposée sous `effets.nouveau.json`. Les fichiers remplacés sont sauvegardés dans `sauvegarde_maj/`.

## Problèmes fréquents

- **Rien n'est ressenti** : refaites la calibration de la veste dans MyOWO. C'est la cause la plus courante.
- **« L'installation a échoué »** : vérifiez votre connexion internet, puis relancez, ou lancez `pip install -r requirements.txt`.
- **« Impossible d'écouter » (pont)** : un ancien pont tourne encore. Fermez-le (Ctrl+C) ou utilisez `arreter_pavlov_owo.bat`.
- **Le pont n'affiche rien quand Pavlov démarre** : lancez bien le pont avant le jeu, avec bHaptics Player déjà ouvert.
- **Gauche et droite inversés** : mettez `angle_positif_vers_droite` à `false` dans `effets.json`.

## Limites connues

- Testé sur une seule configuration. Une mise à jour de Pavlov ou de bHaptics Player peut casser le pont.
- Les battements de coeur sont une estimation de leur rythme.
- Dans MyOWO, le jeu apparaît comme « Unknown Game » (pas d'identifiant de jeu OWO pour l'instant).

## Licence

À choisir (par exemple MIT).
