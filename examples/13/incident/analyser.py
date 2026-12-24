"""Incident du chapitre 13 : des succès annoncés, des services toujours en panne. Missions réelles d'un modèle 4B, sans contrôle de fin."""
import collections
import json
import pathlib

REPARATIONS = {"redemarrer", "purger_disque", "renouveler_certificat"}


def lire():
    texte = (pathlib.Path(__file__).parent / "releve.jsonl").read_text(encoding="utf-8")
    return [json.loads(ligne) for ligne in texte.splitlines()]


def non_verifies(mission, liste_admise=True):
    """Les services réparés, puis jamais relus. Aucun modèle ici : on lit seulement l'ordre des appels.

    « lister_services » donne aussi l'état de chaque service. L'oublier, c'est refuser des missions réussies.
    """
    douteux = set()
    for ligne in mission["journal"]:
        service = ligne.get("arguments", {}).get("service")
        if ligne.get("outil") in REPARATIONS:
            douteux.add(service)
        elif ligne.get("outil") == "lire_etat":
            douteux.discard(service)
        elif ligne.get("outil") == "lister_services" and liste_admise:
            douteux.clear()
    return douteux


if __name__ == "__main__":
    missions = lire()
    print("fin annoncée, état réel :")
    for (annonce, reel), n in collections.Counter((m["etat"], m["etat_reel"]) for m in missions).most_common():
        print(f"   {annonce:<8} {reel:<10} {n:>2}")
    print("\nSuccès annoncés à tort :")
    for m in missions:
        if m["etat"] == "resolu" and m["etat_reel"] != "en marche":
            print(f"   « {m['demande']} »\n      appels : {', '.join(l['outil'] for l in m['journal'] if 'outil' in l)}\n      rapport : {m['reponse']}")
    resolues = [m for m in missions if m["etat"] == "resolu"]
    print("\nRègle « pas de fin sur un service non relu » :")
    for nom, liste_admise in (("lire_etat seul", False), ("lire_etat ou lister_services", True)):
        refusees = [m for m in resolues if non_verifies(m, liste_admise)]
        print(f"   {nom:<30} {len(refusees)} fins refusées sur {len(resolues)}, dont {sum(m['etat_reel'] == 'en marche' for m in refusees)} à tort")
