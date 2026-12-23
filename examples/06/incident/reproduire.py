"""Même réponse, trois tailles de paquet : le contenu affiché change."""
import json

import corrige
import relais

PHRASE = "Le service réseau a redémarré à 9 h 12, après l'arrêt du commutateur n° 3. Aucune donnée perdue."


def flux(phrase=PHRASE):
    blocs = [{"choices": [{"delta": {"content": mot + " "}}]} for mot in phrase.split()]
    return b"".join(b"data: " + json.dumps(b, ensure_ascii=False).encode() + b"\n\n" for b in blocs) + b"data: [DONE]\n\n"


def decouper(octets, taille):
    return [octets[i:i + taille] for i in range(0, len(octets), taille)]


if __name__ == "__main__":
    for taille in (4096, 512, 100):
        print(f"paquets de {taille:4} octets : {''.join(relais.relayer(decouper(flux(), taille)))}")
    print(f"corrigé,   100 octets : {''.join(corrige.relayer(decouper(flux(), 100)))}")
