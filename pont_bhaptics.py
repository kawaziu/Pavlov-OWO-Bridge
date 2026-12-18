##########################################################
#  PAVLOV OWO BRIDGE                                     #
#  Pont communautaire Pavlov VR et veste OWO Skin        #
#                                                        #
#  Developpe par kawaziu                                 #
#  github.com/kawaziu/Pavlov-OWO-Bridge                  #
##########################################################

"""
Pavlov OWO Bridge - le pont entre Pavlov et la veste OWO.

Ce programme se place ENTRE Pavlov et le vrai bHaptics Player :

    Pavlov  --->  [ ce pont, 127.0.0.1:15882 ]  --->  bHaptics Player

Il ne modifie aucun message : il les recopie dans les deux sens (le vrai Player
fait l'authentification) et envoie les effets du jeu au programme C# (owo-pont)
qui pilote la veste OWO.

Option de depannage : --journal enregistre tous les messages dans journal.jsonl.
A n'utiliser que pour comprendre un probleme : ce fichier contient des
identifiants de l'application et grossit a chaque partie.

Prérequis : pip install websockets cryptography
"""
import argparse
import asyncio
import datetime
import ipaddress
import json
import os
import socket
import ssl
import time

import websockets
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

def ip_locale():
    """Adresse de ce PC sur votre réseau (ex. 192.168.1.87). Aucun paquet n'est envoyé."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


parser = argparse.ArgumentParser()
parser.add_argument("--ecoute", default="127.0.0.1",
                    help="adresse où le pont écoute (défaut : 127.0.0.1, celle que vise le jeu)")
parser.add_argument("--port", type=int, default=15882)
parser.add_argument("--amont", default="auto",
                    help="adresse par laquelle joindre le vrai Player (défaut : auto = l'adresse de ce PC sur le réseau)")
parser.add_argument("--port-amont", type=int, default=15882)
parser.add_argument("--owo-port", type=int, default=9876,
                    help="port du programme C# qui pilote la veste OWO (0 = désactivé)")
parser.add_argument("--journal", action="store_true",
                    help="dépannage : enregistre tous les messages dans journal.jsonl")
args = parser.parse_args()
if args.amont == "auto":
    args.amont = ip_locale()

JOURNAL = open("journal.jsonl", "a", encoding="utf-8") if args.journal else None


def noter(sens, contenu):
    if JOURNAL is None:
        return
    ligne = {"t": round(time.time(), 3), "sens": sens, "data": contenu}
    JOURNAL.write(json.dumps(ligne, ensure_ascii=False) + "\n")
    JOURNAL.flush()


def decrire(m):
    """Résumé lisible d'un message pour la console (None = bruit à ne pas afficher)."""
    try:
        d = json.loads(m)
    except Exception:
        return "(binaire)" if isinstance(m, bytes) else "(texte)"
    if isinstance(d, list):  # messages du Player : [{"Type": ..., "Message": ...}]
        types = [x.get("Type", "?") for x in d if isinstance(x, dict)]
        if all(t.startswith("ServerActive") for t in types):
            return None
        return "/".join(types)
    t = d.get("type", "?")
    if t == "SdkPlay":
        try:
            p = json.loads(d["message"])
            return (f"SdkPlay  {p.get('eventName')}  pos={p.get('position')}  "
                    f"intensité={p.get('intensity')}  durée={p.get('duration')}  "
                    f"angle={p.get('offsetAngleX')}  hauteur={p.get('offsetY')}")
        except Exception:
            return "SdkPlay (illisible)"
    return t


SOCK_OWO = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)


def envoyer_owo(m):
    """Transmet un effet SdkPlay au programme C# (par UDP, sur ce PC uniquement)."""
    if args.owo_port == 0:
        return
    try:
        d = json.loads(m)
        if d.get("type") != "SdkPlay":
            return
        effet = json.loads(d["message"])
        SOCK_OWO.sendto(json.dumps(effet).encode("utf-8"), ("127.0.0.1", args.owo_port))
    except Exception:
        pass  # un effet raté ne doit jamais bloquer le jeu


def afficher(sens, m):
    texte = decrire(m)
    if texte is not None:
        print(f"  {sens} : {texte}")


def creer_certificat():
    """Fabrique un certificat de test pour localhost (une seule fois)."""
    if os.path.exists("cert.pem") and os.path.exists("key.pem"):
        return
    cle = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    nom = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(nom)
        .issuer_name(nom)
        .public_key(cle.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=365))
        .add_extension(
            x509.SubjectAlternativeName(
                [
                    x509.DNSName("localhost"),
                    x509.IPAddress(ipaddress.ip_address("127.0.0.1")),
                    x509.IPAddress(ipaddress.ip_address("::1")),
                ]
            ),
            critical=False,
        )
        .sign(cle, hashes.SHA256())
    )
    with open("key.pem", "wb") as f:
        f.write(
            cle.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.TraditionalOpenSSL,
                serialization.NoEncryption(),
            )
        )
    with open("cert.pem", "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))
    print("Certificat créé (cert.pem / key.pem)")


# Connexion vers le vrai Player : on n'y vérifie pas le certificat, car c'est
# un programme de votre propre PC (adresse locale). Ne pas réutiliser ailleurs.
CTX_CLIENT = ssl.create_default_context()
CTX_CLIENT.check_hostname = False
CTX_CLIENT.verify_mode = ssl.CERT_NONE


def chemin_de(ws):
    req = getattr(ws, "request", None)
    return req.path if req is not None else getattr(ws, "path", "/")


async def handler(jeu):
    chemin = chemin_de(jeu)
    print("Jeu connecté :", chemin.split("?")[0])
    noter("chemin", chemin)
    uri = f"wss://{args.amont}:{args.port_amont}{chemin}"
    try:
        async with websockets.connect(
            uri, ssl=CTX_CLIENT, ping_interval=None, max_size=None, open_timeout=5
        ) as player:
            print("  -> relié au vrai bHaptics Player")

            async def jeu_vers_player():
                async for m in jeu:
                    noter("jeu->player", m if isinstance(m, str) else m.hex())
                    afficher("jeu -> Player", m)
                    envoyer_owo(m)
                    await player.send(m)

            async def player_vers_jeu():
                async for m in player:
                    noter("player->jeu", m if isinstance(m, str) else m.hex())
                    afficher("Player -> jeu", m)
                    await jeu.send(m)

            taches = [
                asyncio.create_task(jeu_vers_player()),
                asyncio.create_task(player_vers_jeu()),
            ]
            _, en_attente = await asyncio.wait(taches, return_when=asyncio.FIRST_COMPLETED)
            for t in en_attente:
                t.cancel()
    except (OSError, asyncio.TimeoutError) as e:
        print("  !! Impossible de joindre le vrai bHaptics Player :", e)
        print("     (est-il lancé ? écoute-t-il bien sur", args.amont, "?)")
    except Exception as e:
        print("  Connexion terminée :", repr(e))
    print("Jeu déconnecté")


async def main():
    creer_certificat()
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain("cert.pem", "key.pem")
    if args.amont == args.ecoute and args.port_amont == args.port:
        print("Attention : le pont se renverrait vers lui-même. Utilisez --amont avec l'adresse du PC.")
        return
    try:
        # Le vrai Player écoute sur 0.0.0.0:15882 (toutes les adresses). Sous Windows, un
        # programme peut quand même prendre l'adresse plus précise 127.0.0.1:15882 s'il
        # active SO_REUSEADDR : le jeu (qui vise 127.0.0.1) arrive alors chez nous, et
        # nous joignons le vrai Player par l'adresse du PC sur le réseau.
        sock = socket.socket(socket.AF_INET6 if ":" in args.ecoute else socket.AF_INET)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((args.ecoute, args.port))
        sock.listen(100)
        sock.setblocking(False)
        await websockets.serve(handler, sock=sock, ssl=ctx, ping_interval=None, max_size=None)
    except OSError as e:
        print("Impossible d'écouter sur", args.ecoute, "port", args.port, ":", e)
        print("Un autre programme occupe cette adresse (ancien script encore ouvert ?).")
        return
    print(f"Pont prêt : écoute sur {args.ecoute}:{args.port}, relais vers le vrai Player ({args.amont}:{args.port_amont})")
    print("Ordre : bHaptics Player déjà lancé, ce pont, PUIS Pavlov.")
    if JOURNAL is not None:
        print("Mode dépannage : les messages sont enregistrés dans journal.jsonl.")
    await asyncio.Future()


asyncio.run(main())