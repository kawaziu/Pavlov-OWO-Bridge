##########################################################
#  PAVLOV OWO BRIDGE                                     #
#  Community bridge: Pavlov VR and OWO Skin vest         #
#  Pont communautaire Pavlov VR et veste OWO Skin        #
#                                                        #
#  Developed by / Developpe par kawaziu                  #
#  github.com/kawaziu/Pavlov-OWO-Bridge                  #
##########################################################

"""
[EN] Checks whether a newer version of the project exists on GitHub and offers to install it.
     Called automatically by lancer_pavlov_owo.bat.

     What this script does:
       - compares the local VERSION file with the one in the GitHub repository;
       - if a newer version exists, shows the news and ASKS before installing;
       - backs up every replaced file into the sauvegarde_maj folder;
       - NEVER touches your settings (effets.json): if the new version has different
         ones, they are saved next to it as effets.nouveau.json;
       - offline or on any problem, it does nothing and the launcher goes on normally.

     Exit codes: 0 = nothing to do / declined / impossible ; 2 = update installed.

[FR] Verifie s'il existe une nouvelle version du projet sur GitHub et propose de l'installer.
     Appele automatiquement par lancer_pavlov_owo.bat.

     Ce que fait ce script :
       - compare le fichier VERSION local avec celui du depot GitHub ;
       - s'il y a une version plus recente, affiche les nouveautes et DEMANDE avant d'installer ;
       - sauvegarde les fichiers remplaces dans le dossier sauvegarde_maj ;
       - NE TOUCHE JAMAIS a vos reglages (effets.json) : si la nouvelle version en propose
         de nouveaux, ils sont deposes a cote sous le nom effets.nouveau.json ;
       - hors ligne ou en cas de probleme, il ne fait rien et le lanceur continue normalement.

     Codes de retour : 0 = rien a faire / refuse / impossible ; 2 = mise a jour installee.
"""
import io
import os
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

# ===== [EN] Your GitHub repository, as  name/repository  =====
# ===== [FR] Votre depot GitHub, sous la forme  pseudo/nom-du-depot =====
DEPOT = "kawaziu/Pavlov-OWO-Bridge"
BRANCHE = "main"
# ==========================================================================

# [EN] (Environment variables are only used for tests.)
# [FR] (Les variables d'environnement servent uniquement aux tests.)
URL_BASE = os.environ.get("PAVLOV_OWO_URL_BASE",
                          f"https://raw.githubusercontent.com/{DEPOT}/{BRANCHE}")
URL_ZIP = os.environ.get("PAVLOV_OWO_URL_ZIP",
                         f"https://github.com/{DEPOT}/archive/refs/heads/{BRANCHE}.zip")

ICI = Path(__file__).resolve().parent

# [EN] Your settings: never overwritten. If the repository has a different version,
#      it is saved next to yours as effets.nouveau.json.
# [FR] Vos reglages : jamais ecrases. Si le depot en propose une nouvelle version,
#      elle est deposee a cote sous le nom effets.nouveau.json.
REGLAGES = {"effets.json"}
# [EN] Files that belong to your PC: never overwritten, never replaced.
# [FR] Fichiers propres a votre PC : jamais ecrases, jamais remplaces.
PRIVES = {"cert.pem", "key.pem", "journal.jsonl",
          "evenements.txt", "catalogue.txt", "eventlist.txt", "sdkplay.txt"}
# [EN] Folders that are never copied.
# [FR] Dossiers jamais copies.
IGNORES = {"bin", "obj", ".git", ".github", "__pycache__", "sauvegarde_maj"}

try:
    sys.stdout.reconfigure(errors="replace")
except Exception:
    pass


def dire(en, fr):
    """[EN] Prints a message in English then in French. [FR] Affiche un message en anglais puis en francais."""
    print(en)
    print(fr)


def telecharger(url, timeout=6):
    """[EN] Downloads a URL. [FR] Telecharge une adresse."""
    req = urllib.request.Request(url, headers={"User-Agent": "pavlov-owo-bridge-updater"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def lire_version(texte):
    """[EN] '1.0.2' -> (1, 0, 2), None if unreadable. [FR] '1.0.2' -> (1, 0, 2), None si illisible."""
    try:
        return tuple(int(x) for x in texte.strip().split("."))
    except ValueError:
        return None


def installer():
    """[EN] Downloads the repository and copies the new files. [FR] Telecharge le depot et copie les nouveaux fichiers."""
    donnees = telecharger(URL_ZIP, timeout=90)
    zf = zipfile.ZipFile(io.BytesIO(donnees))
    stamp = time.strftime("%Y-%m-%d_%H%M%S")
    sauvegarde = ICI / "sauvegarde_maj" / stamp
    version_contenu = None
    remplaces, nouveaux_reglages = 0, []

    for info in zf.infolist():
        if info.is_dir():
            continue
        # [EN] drop the root folder of the zip / [FR] on retire le dossier racine du zip
        parties = Path(info.filename).parts[1:]
        if not parties or ".." in parties or any(p in IGNORES for p in parties):
            continue
        rel = Path(*parties)
        destination = (ICI / rel).resolve()
        # [EN] safety: nothing outside the project folder / [FR] securite : rien en dehors du dossier du projet
        if ICI not in destination.parents:
            continue
        contenu = zf.read(info)

        if rel == Path("VERSION"):
            version_contenu = contenu  # [EN] written last / [FR] ecrit en dernier, une fois tout copie
            continue

        if rel.name in PRIVES:
            continue

        if rel.name in REGLAGES:
            if not destination.exists():
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(contenu)
            elif destination.read_bytes() != contenu:
                alt = destination.with_name(f"{destination.stem}.nouveau{destination.suffix}")
                alt.write_bytes(contenu)
                nouveaux_reglages.append(alt.name)
            continue

        if destination.exists():
            if destination.read_bytes() == contenu:
                continue
            copie = sauvegarde / rel
            copie.parent.mkdir(parents=True, exist_ok=True)
            copie.write_bytes(destination.read_bytes())
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(contenu)
        remplaces += 1

    if version_contenu is not None:
        (ICI / "VERSION").write_bytes(version_contenu)

    print()
    dire(f"Update installed: {remplaces} file(s) updated.",
         f"Mise a jour installee : {remplaces} fichier(s) mis a jour.")
    if sauvegarde.exists():
        dire(f"Previous versions saved in: {sauvegarde}",
             f"Anciennes versions sauvegardees dans : {sauvegarde}")
    for nom in nouveaux_reglages:
        dire(f"Your settings were NOT changed. The new version offers different ones: {nom}",
             f"Vos reglages n'ont PAS ete modifies. La nouvelle version en propose d'autres : {nom}")
        dire("  (compare them with your file, then copy what you like)",
             "  (comparez-les avec votre fichier, puis recopiez ce qui vous interesse)")


def main():
    # [EN] Repository not configured yet: check nothing. [FR] Depot pas encore configure : on ne verifie rien.
    if "VOTRE_PSEUDO" in DEPOT and "PAVLOV_OWO_URL_BASE" not in os.environ:
        return 0

    fichier_local = ICI / "VERSION"
    texte_local = fichier_local.read_text(encoding="utf-8-sig") if fichier_local.exists() else "0.0.0"
    locale = lire_version(texte_local) or (0, 0, 0)

    try:
        texte_distant = telecharger(URL_BASE + "/VERSION").decode("utf-8-sig")
    except Exception:
        dire("(Update check impossible: offline?)",
             "(Verification des mises a jour impossible : hors ligne ?)")
        return 0
    distante = lire_version(texte_distant)
    if distante is None or distante <= locale:
        return 0

    print("=" * 60)
    print(f" New version available / Nouvelle version disponible : {texte_distant.strip()}"
          f"  (yours / la votre : {texte_local.strip()})")
    print("=" * 60)
    try:
        nouveautes = telecharger(URL_BASE + "/NOUVEAUTES.txt").decode("utf-8-sig")
        print("\n".join(nouveautes.strip().splitlines()[:12]))
        print()
    except Exception:
        pass

    try:
        reponse = input("Install the update now? / Installer la mise a jour maintenant ? (Y/N - O/N) ").strip().lower()
    except EOFError:
        reponse = "n"
    if reponse not in ("o", "oui", "y", "yes"):
        dire("OK, continuing with your current version.",
             "D'accord, on continue avec votre version actuelle.")
        print()
        return 0

    try:
        installer()
    except Exception as e:
        dire(f"The update failed ({e}). Your current version is kept.",
             f"La mise a jour a echoue ({e}). Votre version actuelle est conservee.")
        return 0
    return 2


sys.exit(main())