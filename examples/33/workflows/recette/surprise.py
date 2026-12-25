"""L'incident surprise : une panne tirée au hasard, que vous diagnostiquez sans savoir laquelle.

    python3 surprise.py demarrer             la plateforme, saine
    python3 surprise.py provoquer [GRAINE]   casse quelque chose, et ne dit pas quoi ; le chronomètre part
    python3 surprise.py verifier             pose cinq questions ; rend 0 et la durée si le service est rétabli
    python3 surprise.py reveler              dit ce qui avait été cassé, et répare s'il le faut
    python3 surprise.py arreter              supprime tout"""
import json
import os
import pathlib
import random
import secrets
import sys
import tempfile
import time

from plateforme import API, Plateforme

ICI = pathlib.Path(__file__).resolve().parent
ETAT = pathlib.Path(tempfile.gettempdir()) / f"surprise-{os.getuid()}.json"


def ecrire(**etat):
    with open(os.open(ETAT, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(etat, f)


def main(geste="", graine=None):
    if geste == "demarrer":
        mot = secrets.token_hex(12)
        ecrire(mot=mot)
        p = Plateforme(ICI.parents[3])
        p.env["MOT_DE_PASSE"] = mot
        p.demarrer()
        print(f"Prête : {API}/v1/questions\nPour vos commandes, dans {ICI} :\n    export MOT_DE_PASSE={mot}")
        return 0
    if geste not in ("provoquer", "verifier", "reveler", "arreter") or not ETAT.exists():
        print(__doc__)
        return 2
    etat = json.loads(ETAT.read_text(encoding="utf-8"))
    p = Plateforme(ICI.parents[3])
    p.env["MOT_DE_PASSE"] = etat["mot"]
    if geste == "provoquer":
        panne = random.Random(graine).choice(sorted(p.PANNES))
        p.casser(panne)
        ecrire(mot=etat["mot"], panne=panne, debut=time.time())
        print("Quelque chose vient de tomber. Le chronomètre tourne.")
    elif geste == "verifier":
        codes = [p.demander("Le service répond-il ?", 10) for _ in range(5)]
        retabli = all(code == 201 and duree < 2000 for code, duree in codes)
        print("rétabli" if retabli else "pas rétabli", *(f"{code or 'aucune'} en {duree / 1000:.1f} s," for code, duree in codes),
              f"{(time.time() - etat.get('debut', time.time())) / 60:.1f} min depuis la panne")
        return int(not retabli)
    elif geste == "reveler":
        print("La panne était :", etat.get("panne", "aucune"))
        if etat.get("panne") and any(p.demander("Encore en panne ?", 10)[0] != 201 for _ in range(2)):
            p.reparer(etat["panne"])
            print("réparée, retour en", p.attendre_le_retour() / 1000, "s")
    else:
        p.detruire()
        ETAT.unlink()
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
