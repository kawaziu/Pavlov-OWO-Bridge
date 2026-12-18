##########################################################
#  PAVLOV OWO BRIDGE                                     #
#  Community bridge: Pavlov VR and OWO Skin vest         #
#  Pont communautaire Pavlov VR et veste OWO Skin        #
#                                                        #
#  Developed by / Developpe par kawaziu                  #
#  github.com/kawaziu/Pavlov-OWO-Bridge                  #
##########################################################

"""
[EN] Pavlov OWO Bridge - the bridge between Pavlov and the OWO vest.

     This program sits BETWEEN Pavlov and the real bHaptics Player:

         Pavlov  --->  [ this bridge, 127.0.0.1:15882 ]  --->  bHaptics Player

     It does not change any message: it copies them in both directions (the real
     Player does the authentication) and sends the game's effects to the C# program
     (owo-pont) which drives the OWO vest.

     Troubleshooting option: --journal records every message in journal.jsonl.
     Use it only to understand a problem: that file contains application
     identifiers and grows with every game.

[FR] Pavlov OWO Bridge - le pont entre Pavlov et la veste OWO.

     Ce programme se place ENTRE Pavlov et le vrai bHaptics Player :

         Pavlov  --->  [ ce pont, 127.0.0.1:15882 ]  --->  bHaptics Player

     Il ne modifie aucun message : il les recopie dans les deux sens (le vrai Player
     fait l'authentification) et envoie les effets du jeu au programme C# (owo-pont)
     qui pilote la veste OWO.

     Option de depannage : --journal enregistre tous les messages dans journal.jsonl.
     A n'utiliser que pour comprendre un probleme : ce fichier contient des
     identifiants de l'application et grossit a chaque partie.

[EN] Requirements: pip install websockets cryptography
[FR] Prerequis : pip install websockets cryptography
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


def dire(en, fr):
    """[EN] Prints a message in English then in French. [FR] Affiche un message en anglais puis en francais."""
    print(en)
    print(fr)


def ip_locale():
    """[EN] This PC's address on your network (e.g. 192.168.1.87). No packet is sent.
    [FR] Adresse de ce PC sur votre reseau (ex. 192.168.1.87). Aucun paquet n'est envoye."""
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
                    help="address the bridge listens on (default 127.0.0.1, the one the game uses) / "
                         "adresse ou le pont ecoute (defaut : 127.0.0.1, celle que vise le jeu)")
parser.add_argument("--port", type=int, default=15882)
parser.add_argument("--amont", default="auto",
                    help="address used to reach the real Player (default auto = this PC's network address) / "
                         "adresse pour joindre le vrai Player (defaut : auto = l'adresse de ce PC sur le reseau)")
parser.add_argument("--port-amont", type=int, default=15882)
parser.add_argument("--owo-port", type=int, default=9876,
                    help="port of the C# program driving the OWO vest (0 = disabled) / "
                         "port du programme C# qui pilote la veste OWO (0 = desactive)")
parser.add_argument("--journal", action="store_true",
                    help="troubleshooting: records every message in journal.jsonl / "
                         "depannage : enregistre tous les messages dans journal.jsonl")
args = parser.parse_args()
if args.amont == "auto":
    args.amont = ip_locale()

JOURNAL = open("journal.jsonl", "a", encoding="utf-8") if args.journal else None


def noter(sens, contenu):
    """[EN] Writes a line in the journal (only with --journal). [FR] Ecrit une ligne dans le journal (seulement avec --journal)."""
    if JOURNAL is None:
        return
    ligne = {"t": round(time.time(), 3), "sens": sens, "data": contenu}
    JOURNAL.write(json.dumps(ligne, ensure_ascii=False) + "\n")
    JOURNAL.flush()


def decrire(m):
    """[EN] Readable summary of a message for the console (None = noise, not shown).
    [FR] Resume lisible d'un message pour la console (None = bruit a ne pas afficher)."""
    try:
        d = json.loads(m)
    except Exception:
        return "(binary / binaire)" if isinstance(m, bytes) else "(text / texte)"
    if isinstance(d, list):  # [EN] Player messages / [FR] messages du Player : [{"Type": ..., "Message": ...}]
        types = [x.get("Type", "?") for x in d if isinstance(x, dict)]
        if all(t.startswith("ServerActive") for t in types):
            return None
        return "/".join(types)
    t = d.get("type", "?")
    if t == "SdkPlay":
        try:
            p = json.loads(d["message"])
            return (f"SdkPlay  {p.get('eventName')}  pos={p.get('position')}  "
                    f"intensity/intensite={p.get('intensity')}  duration/duree={p.get('duration')}  "
                    f"angle={p.get('offsetAngleX')}  height/hauteur={p.get('offsetY')}")
        except Exception:
            return "SdkPlay (unreadable / illisible)"
    return t


SOCK_OWO = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)


def envoyer_owo(m):
    """[EN] Forwards an SdkPlay effect to the C# program (UDP, on this PC only).
    [FR] Transmet un effet SdkPlay au programme C# (par UDP, sur ce PC uniquement)."""
    if args.owo_port == 0:
        return
    try:
        d = json.loads(m)
        if d.get("type") != "SdkPlay":
            return
        effet = json.loads(d["message"])
        SOCK_OWO.sendto(json.dumps(effet).encode("utf-8"), ("127.0.0.1", args.owo_port))
    except Exception:
        pass  # [EN] a failed effect must never block the game / [FR] un effet rate ne doit jamais bloquer le jeu


def afficher(sens, m):
    texte = decrire(m)
    if texte is not None:
        print(f"  {sens} : {texte}")


def creer_certificat():
    """[EN] Makes a test certificate for localhost (only once).
    [FR] Fabrique un certificat de test pour localhost (une seule fois)."""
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
    dire("Certificate created (cert.pem / key.pem)",
         "Certificat cree (cert.pem / key.pem)")


# [EN] Connection to the real Player: the certificate is not checked, because it is a
#      program on your own PC (local address). Do not reuse this elsewhere.
# [FR] Connexion vers le vrai Player : on n'y verifie pas le certificat, car c'est
#      un programme de votre propre PC (adresse locale). Ne pas reutiliser ailleurs.
CTX_CLIENT = ssl.create_default_context()
CTX_CLIENT.check_hostname = False
CTX_CLIENT.verify_mode = ssl.CERT_NONE


def chemin_de(ws):
    req = getattr(ws, "request", None)
    return req.path if req is not None else getattr(ws, "path", "/")


async def handler(jeu):
    """[EN] Handles one game connection: relays both ways. [FR] Gere une connexion du jeu : relaie dans les deux sens."""
    chemin = chemin_de(jeu)
    dire("Game connected: " + chemin.split("?")[0],
         "Jeu connecte : " + chemin.split("?")[0])
    noter("chemin", chemin)
    uri = f"wss://{args.amont}:{args.port_amont}{chemin}"
    try:
        async with websockets.connect(
            uri, ssl=CTX_CLIENT, ping_interval=None, max_size=None, open_timeout=5
        ) as player:
            print("  -> linked to the real bHaptics Player / relie au vrai bHaptics Player")

            async def jeu_vers_player():
                async for m in jeu:
                    noter("jeu->player", m if isinstance(m, str) else m.hex())
                    afficher("game/jeu -> Player", m)
                    envoyer_owo(m)
                    await player.send(m)

            async def player_vers_jeu():
                async for m in player:
                    noter("player->jeu", m if isinstance(m, str) else m.hex())
                    afficher("Player -> game/jeu", m)
                    await jeu.send(m)

            taches = [
                asyncio.create_task(jeu_vers_player()),
                asyncio.create_task(player_vers_jeu()),
            ]
            _, en_attente = await asyncio.wait(taches, return_when=asyncio.FIRST_COMPLETED)
            for t in en_attente:
                t.cancel()
    except (OSError, asyncio.TimeoutError) as e:
        print("  !! Cannot reach the real bHaptics Player / Impossible de joindre le vrai bHaptics Player :", e)
        print(f"     (is it running, and listening on {args.amont}? / est-il lance, et ecoute-t-il sur {args.amont} ?)")
    except Exception as e:
        print("  Connection ended / Connexion terminee :", repr(e))
    dire("Game disconnected", "Jeu deconnecte")


async def main():
    creer_certificat()
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain("cert.pem", "key.pem")
    if args.amont == args.ecoute and args.port_amont == args.port:
        dire("Warning: the bridge would send everything back to itself. Use --amont with this PC's address.",
             "Attention : le pont se renverrait vers lui-meme. Utilisez --amont avec l'adresse du PC.")
        return
    try:
        # [EN] The real Player listens on 0.0.0.0:15882 (all addresses). On Windows, a program
        #      can still take the more precise address 127.0.0.1:15882 if it enables SO_REUSEADDR:
        #      the game (which aims at 127.0.0.1) then reaches us, and we reach the real Player
        #      through this PC's network address.
        # [FR] Le vrai Player ecoute sur 0.0.0.0:15882 (toutes les adresses). Sous Windows, un
        #      programme peut quand meme prendre l'adresse plus precise 127.0.0.1:15882 s'il
        #      active SO_REUSEADDR : le jeu (qui vise 127.0.0.1) arrive alors chez nous, et
        #      nous joignons le vrai Player par l'adresse du PC sur le reseau.
        sock = socket.socket(socket.AF_INET6 if ":" in args.ecoute else socket.AF_INET)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((args.ecoute, args.port))
        sock.listen(100)
        sock.setblocking(False)
        await websockets.serve(handler, sock=sock, ssl=ctx, ping_interval=None, max_size=None)
    except OSError as e:
        print(f"Cannot listen on {args.ecoute} port {args.port}: {e}")
        print(f"Impossible d'ecouter sur {args.ecoute} port {args.port} : {e}")
        dire("Another program uses this address (old script still open?).",
             "Un autre programme occupe cette adresse (ancien script encore ouvert ?).")
        return
    dire(f"Bridge ready: listening on {args.ecoute}:{args.port}, relaying to the real Player ({args.amont}:{args.port_amont})",
         f"Pont pret : ecoute sur {args.ecoute}:{args.port}, relais vers le vrai Player ({args.amont}:{args.port_amont})")
    dire("Order: bHaptics Player already running, this bridge, THEN Pavlov.",
         "Ordre : bHaptics Player deja lance, ce pont, PUIS Pavlov.")
    if JOURNAL is not None:
        dire("Troubleshooting mode: messages are recorded in journal.jsonl.",
             "Mode depannage : les messages sont enregistres dans journal.jsonl.")
    await asyncio.Future()


asyncio.run(main())