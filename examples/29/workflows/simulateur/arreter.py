"""Arrête l'agent, et mesure combien de temps cela prend. Ou autorise la reprise.

    python3 arreter.py NOM "motif"
    python3 arreter.py --reprendre NOM
"""
import json
import sys
import time

from jouer import SORTIES, Superviseur


def main():
    fichier, recu = SORTIES / "ARRET", SORTIES / "ARRET.recu"
    if sys.argv[1] == "--reprendre":
        journal = SORTIES / "service.journal"
        with Superviseur(journal.with_suffix(".politique"), journal) as s:
            r = s(reprendre=sys.argv[2], t=int(json.loads(journal.read_text(encoding="utf-8").splitlines()[-1])["t"]))
        if "erreur" in r:
            sys.exit(r["erreur"])
        fichier.unlink(missing_ok=True)
        return print("reprise autorisée")
    SORTIES.mkdir(parents=True, exist_ok=True)
    recu.unlink(missing_ok=True)
    debut = time.time()
    temporaire = SORTIES / "ARRET.ecriture"
    temporaire.write_text(json.dumps({"par": sys.argv[1], "motif": sys.argv[2]}, ensure_ascii=False), encoding="utf-8")
    temporaire.rename(fichier)                                     # Le fichier apparaît d'un coup, complet.
    while time.time() - debut < 30:
        if recu.exists() and (texte := recu.read_text(encoding="utf-8")):
            r = json.loads(texte)
            return print(f"arrêté en {r['instant'] - debut:.2f} s, missions arrêtées : {', '.join(r['arretees']) or 'aucune'}, actions en cours : {r['en_cours'] or 'aucune'}")
        time.sleep(0.01)
    sys.exit("pas de réponse en 30 s. L'ordre reste en place : coupez les droits de l'agent à la source.")


if __name__ == "__main__":
    main()
