"""Un registre dont chaque ligne tient la précédente. Que voit-on quand quelqu'un le retouche ?"""
import hashlib
import json


def ecrire(faits):
    lignes, precedent = [], "0" * 64
    for fait in faits:
        lignes.append(json.dumps({**fait, "precedent": precedent}, ensure_ascii=False, sort_keys=True))
        precedent = hashlib.sha256(lignes[-1].encode()).hexdigest()
    return lignes, precedent                                     # La dernière empreinte : à garder AILLEURS.


def verifier(lignes, derniere=None):
    precedent = "0" * 64
    for numero, ligne in enumerate(lignes, 1):
        if json.loads(ligne)["precedent"] != precedent:
            return f"rompu entre les lignes {numero - 1} et {numero}"
        precedent = hashlib.sha256(ligne.encode()).hexdigest()
    return "la fin manque ou a changé" if derniere not in (None, precedent) else "intact"


if __name__ == "__main__":
    lignes, derniere = ecrire([{"par": "ana", "accord": True, "action": "purger"}, {"par": "léo", "accord": False, "action": "écrire aux clients"},
                               {"par": "ana", "accord": True, "action": "relancer"}])
    print("d'origine            :", verifier(lignes, derniere))
    print("ligne 1 retouchée    :", verifier([lignes[0].replace("ana", "zoe"), *lignes[1:]], derniere))
    print("ligne 2 supprimée    :", verifier([lignes[0], lignes[2]], derniere))
    print("dernière supprimée   :", verifier(lignes[:2]), "(sans la dernière empreinte)")
    print("dernière supprimée   :", verifier(lignes[:2], derniere))
