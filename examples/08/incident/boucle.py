"""L'agent appelle le même outil sans s'arrêter. Cinq versions du même outil, le même modèle.

    python3 boucle.py                    relit les traces enregistrées
    LLM_BASE_URL=… LLM_MODEL=… python3 boucle.py --enregistrer
"""
import json
import pathlib
import sys

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent / "mesures"))
from commun import appeler, outil  # noqa: E402

CONSIGNE = "Tu aides à exploiter un serveur Linux. Utilise les outils, puis réponds brièvement."
QUESTION = "La sauvegarde de cette nuit est-elle terminée et correcte ?"
CONTRAT = outil("etat_sauvegarde", "Donne l'état de la dernière sauvegarde.", numero=("integer", "Numéro. 0 : la dernière."))
VERSIONS = {
    "réponse vide": lambda essai: "",
    "« aucun résultat »": lambda essai: json.dumps({"resultat": [], "message": "aucun résultat"}, ensure_ascii=False),
    "« numéro suivant »": lambda essai: json.dumps(
        {"erreur": f"rien sous ce numéro, essayez le numéro {essai}"}, ensure_ascii=False),
    "« en cours, réessayez »": lambda essai: json.dumps({"etat": "en cours", "conseil": "réessayez"}, ensure_ascii=False),
    "état daté, sans invitation": lambda essai: json.dumps(
        {"etat": "en cours", "avancement": "62 %", "fin_prevue": "09:40",
         "conseil": "L'état ne changera pas avant 09:40. Donnez cette réponse à la personne."}, ensure_ascii=False),
}


def lancer(rediger, maximum=12):
    messages = [{"role": "system", "content": CONSIGNE}, {"role": "user", "content": QUESTION}]
    trace, jetons = [], 0
    for _ in range(maximum):
        message, lus = appeler(messages, [CONTRAT])
        jetons += lus
        appels = message.get("tool_calls") or []
        if not appels:
            return {"appels": trace, "jetons": jetons, "reponse": message["content"]}
        messages.append(message)
        for appel in appels:
            trace.append(appel["function"]["arguments"])
            messages.append({"role": "tool", "tool_call_id": appel["id"], "content": rediger(len(trace))})
    return {"appels": trace, "jetons": jetons, "reponse": None}


if __name__ == "__main__":
    fichier = ICI / "traces.json"
    if "--enregistrer" in sys.argv:
        fichier.write_text(json.dumps({nom: lancer(v) for nom, v in VERSIONS.items()}, ensure_ascii=False, indent=1) + "\n")
    for nom, t in json.loads(fichier.read_text()).items():
        fin = "arrêté au 12e tour" if t["reponse"] is None else "a répondu"
        print(f"{nom:28}{len(t['appels']):3} appels, {len(set(t['appels']))} différents, {t['jetons']:6} jetons lus, {fin}")
