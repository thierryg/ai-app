"""Le retour d'expérience : ce que les nuits passées demandent de changer.

    python3 retour.py                                              # après quelques « nuit.py »
"""
import json

from nuit import SORTIES


def lecons(nom, h):
    """Une panne sans leçon est une panne qui reviendra."""
    if h.get("vue") is None:
        return ["personne n'a rien vu : quelle mesure manquait ?"]
    r = []
    if h["issue"] == "appel":
        r.append(f"écrire un runbook pour {h['cause']}, ou décider qu'il n'en faut pas")
    if h["issue"] in ("échec", "inutile", "refusé"):
        r.append(f"runbook {h['issue']} : relire sa condition et sa vérification")
    if "aucune alerte sur ce service" in h["contre"]:
        r.append(f"{h['cause']} est muet : lui ajouter une mesure")
    return r


def main():
    nuits = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted(SORTIES.glob("*.json"))}
    moyenne = {quoi: [h[quoi] - h["panne"] for h in nuits.values() if h.get(quoi)] for quoi in ("vue", "comprise", "retabli")}
    for quoi, durees in moyenne.items():
        print(f"{quoi:9} {sum(durees) / len(durees) / 60 if durees else 0:4.0f} min en moyenne, {len(durees)} nuits sur {len(nuits)}")
    print("\nÀ faire, par quelqu'un, avec une date :")
    for nom, h in nuits.items():
        for l in lecons(nom, h):
            print(f"  [{nom}] {l}")


if __name__ == "__main__":
    main()
