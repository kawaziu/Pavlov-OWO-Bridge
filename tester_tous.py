"""
Envoie UN PAR UN les 25 effets de Pavlov a la veste, pour regler les intensites.
Le programme OWO (dotnet run dans owo-pont) doit etre lance.

Usage :  python tester_tous.py [pause_en_secondes]     (defaut : 4)
Arret  :  Ctrl+C
"""
import json
import socket
import sys
import time

PORT = 9876
pause = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0

# (nom, angle, hauteur)
EFFETS = [
    ("recoil-pistol-left", 0, 0), ("recoil-pistol-right", 0, 0),
    ("recoil-rifle-left", 0, 0), ("recoil-rifle-right", 0, 0),
    ("recoil-smg-left", 0, 0), ("recoil-smg-right", 0, 0),
    ("recoil-heavy-left", 0, 0), ("recoil-heavy-right", 0, 0),
    ("hit-gun", 0, 0), ("hit-gun", 90, 0), ("hit-gun", 180, 0), ("hit-gun", 270, 0),
    ("headshot", 0, 0),
    ("explosion", 0, 0), ("flashbomb", 0, 0),
    ("slash-knife-left", 0, 0), ("slash-knife-right", 0, 0),
    ("grab-left", 0, 0), ("grab-right", 0, 0),
    ("jump", 0, 0), ("landing", 0, 0),
    ("heartbeat-normal", 0, 0), ("heartbeat-fast", 0, 0),
    ("dead", 0, 0), ("respawn", 0, 0),
    ("game_start", 0, 0), ("win", 0, 0), ("lose", 0, 0),
]

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
for i, (nom, angle, haut) in enumerate(EFFETS, 1):
    effet = {"eventName": nom, "requestId": i, "position": 0, "intensity": 1.0,
             "duration": 1.0, "offsetAngleX": angle, "offsetY": haut}
    extra = f"  (angle {angle})" if nom == "hit-gun" else ""
    print(f"[{i}/{len(EFFETS)}] {nom}{extra}")
    sock.sendto(json.dumps(effet).encode("utf-8"), ("127.0.0.1", PORT))
    time.sleep(pause)
print("Termine.")
