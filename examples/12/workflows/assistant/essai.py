"""Scénario de bout en bout : une question simple, une double, une suite, une sans réponse, puis les droits."""
import json
import pathlib
import time
import urllib.request

REGLAGES = dict(l.split("=", 1) for l in (pathlib.Path(__file__).parent / ".env").read_text().split() if "=" in l and not l.startswith("#"))


def demander(question, *historique, jeton="JETON_MESURE"):
    requete = urllib.request.Request("http://127.0.0.1:8113/questions", json.dumps({"question": question, "historique": historique}).encode(),
                                     {"Content-Type": "application/json", "Authorization": f"Bearer {REGLAGES[jeton]}"})
    debut = time.perf_counter()
    with urllib.request.urlopen(requete, timeout=180) as r:
        sortie = json.load(r)
    print(f"\n« {question} »\n   {sortie['statut']}, {time.perf_counter() - debut:.0f} s, recherches : {sortie['recherches']}")
    if sortie["reponse"]:
        print("  ", sortie["reponse"])
    for c in sortie["citations"]:
        print(f"      [{c['titre']}] « {' '.join(c['extrait'].split())} »")
    return sortie


assert demander("Combien de temps un compte reste-t-il verrouillé ?")["statut"] == "complet"
demander("Un certificat public a expiré : en combien de temps faut-il répondre ?")
demander("Et les certificats internes, ils durent combien de temps ?", "Comment sont renouvelés les certificats publics ?")
assert demander("Quelle est la capitale de l'Australie ?")["statut"] == "absent"
print("\n--- Même question, deux personnes")
assert "280" in demander("Quel est le montant de la prime d'astreinte ?")["reponse"]
assert "280" not in demander("Quel est le montant de la prime d'astreinte ?", jeton="JETON_SUPPORT")["reponse"]
print("\nScénario réussi.")
