##########################################################
#  PAVLOV OWO BRIDGE                                     #
#  Pont communautaire Pavlov VR et veste OWO Skin        #
#                                                        #
#  Developpe par kawaziu                                 #
#  github.com/kawaziu/Pavlov-OWO-Bridge                  #
##########################################################

"""
Simule un effet de Pavlov pour tester la veste SANS lancer le jeu.

Usage :  python envoyer_test.py NOM [angle] [hauteur] [intensité]

Exemples :
  python envoyer_test.py explosion
  python envoyer_test.py hit-gun 0      (impact de face)
  python envoyer_test.py hit-gun 90     (impact sur un côté)
  python envoyer_test.py hit-gun 180    (impact de dos)
  python envoyer_test.py hit-gun 270    (impact sur l'autre côté)
  python envoyer_test.py hit-gun 0 -0.3 (impact de face, plus bas)
"""
import json
import socket
import sys

PORT = 9876
nom = sys.argv[1] if len(sys.argv) > 1 else "hit-gun"
angle = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
haut = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
intensite = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0

effet = {"eventName": nom, "requestId": 1, "position": 0, "intensity": intensite,
         "duration": 1.0, "offsetAngleX": angle, "offsetY": haut}
socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(
    json.dumps(effet).encode("utf-8"), ("127.0.0.1", PORT))
print("Envoyé :", effet)