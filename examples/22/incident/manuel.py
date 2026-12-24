"""Écrit donnees/agent-manuel.json : la consigne de l'agent, suivie du manuel d'exploitation de l'entreprise.

En production, une consigne fait souvent plusieurs milliers de jetons. C'est là que le cache du moteur compte.
"""
import json
import pathlib

DONNEES = pathlib.Path(__file__).resolve().parents[1] / "donnees"
SERVICES = {"boutique": "le site où les clients commandent", "api": "le programme entre le site et les données", "base": "les commandes et les comptes",
            "cache": "les pages souvent demandées, gardées en mémoire", "paie": "les salaires, calculés le 25 de chaque mois"}
SYMPTOMES = {
    "plus d'espace libre": "le disque est plein. Purger le disque de ce service, puis le redémarrer, puis relire son état. Ne purger que ce service.",
    "certificat expiré": "les connexions chiffrées sont refusées. Renouveler le certificat, redémarrer, puis relire l'état.",
    "arrêt demandé": "quelqu'un a arrêté le service. Le redémarrer une fois, puis relire l'état.",
    "code 137": "la mémoire manque et le système a tué le service. Un second redémarrage ne changera rien : conclure « impossible » et demander plus de mémoire.",
    "ne répond pas": "une dépendance est arrêtée. Lire l'état de chaque dépendance, réparer celle qui est en panne, puis revenir à ce service.",
    "erreur de lecture": "le matériel est peut-être en cause. Ne rien purger, ne rien redémarrer : conclure « impossible » et demander un remplacement.",
    "démarrage terminé": "c'est la ligne normale d'un service en marche. Il n'y a rien à réparer.",
}


def manuel():
    parties = ["Manuel d'exploitation. Il décrit chaque service, puis ce que veut dire chaque message de son journal."]
    for nom, role in SERVICES.items():
        parties.append(f"\nService « {nom} » : {role}.")
        parties += [f"- Journal de {nom}, message « {message} » : {sens}" for message, sens in SYMPTOMES.items()]
    return "\n".join(parties)


if __name__ == "__main__":
    reglages = json.loads((DONNEES / "agent.json").read_text("utf-8"))
    reglages["consigne"] += "\n\n" + manuel()
    (DONNEES / "agent-manuel.json").write_text(json.dumps(reglages, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(len(reglages["consigne"]), "caractères")
