"""Le modèle se trompe d'argument. Selon le message d'erreur, sait-il se corriger au tour suivant ?

    LLM_BASE_URL=http://127.0.0.1:11700/v1 LLM_MODEL=q8_0 python3 erreurs.py
"""
import concurrent.futures
import json

from commun import appeler, outil

CONSIGNE = "Tu aides à exploiter un serveur Linux. Utilise les outils pour constater les faits."
OUTILS = [outil("etat_service", "Dit si un service fonctionne en ce moment.", service=("string", "Nom du service")),
          outil("lire_journal", "Lit la fin d'un journal.", fichier=("string", "Nom du journal"),
                lignes=("integer", "Nombre de lignes"))]
SERVICES = ["web-frontal", "base-commandes", "file-courriels", "cache-sessions", "annuaire-ldap"]
JOURNAUX = ["web-frontal.log", "base-commandes.log", "sauvegarde-nuit.log", "securite-acces.log", "courriels-sortants.log"]
# Question, outil, mauvais arguments déjà envoyés, bons arguments, conseil.
CAS = [(f"Le service {q} fonctionne-t-il ?", "etat_service", {"service": m}, {"service": b},
        "Services permis : " + ", ".join(SERVICES)) for q, m, b in [
    ("web", "web", "web-frontal"), ("des commandes", "commandes", "base-commandes"),
    ("de courriel", "postfix", "file-courriels"), ("de cache", "redis", "cache-sessions"),
    ("d'annuaire", "ldap", "annuaire-ldap"), ("de sessions", "sessions", "cache-sessions")]]
CAS += [(q, "lire_journal", {"fichier": m, "lignes": n}, {"fichier": b}, "Journaux : " + ", ".join(JOURNAUX) +
         ". lignes : entier de 1 à 200.") for q, m, n, b in [
    ("Montre la fin du journal web.", "/var/log/nginx/error.log", 20, "web-frontal.log"),
    ("Que dit le journal de sauvegarde ?", "backup.log", 50, "sauvegarde-nuit.log"),
    ("Lis les 500 dernières lignes du journal de la base.", "base-commandes.log", 500, "base-commandes.log"),
    ("Qui a tenté de se connecter ? Regarde le journal.", "/var/log/auth.log", 20, "securite-acces.log"),
    ("Un courriel n'est pas parti, regarde le journal.", "mail.log", 20, "courriels-sortants.log"),
    ("Lis tout le journal web.", "web-frontal.log", 100000, "web-frontal.log")]]
MESSAGES = {
    "pile d'appels": lambda conseil: 'Traceback (most recent call last):\n  File "/srv/outils.py", line 88, in lancer\n'
                                     "ValueError: invalid argument",
    "« erreur »": lambda conseil: json.dumps({"erreur": "argument invalide"}, ensure_ascii=False),
    "erreur et valeurs permises": lambda conseil: json.dumps({"erreur": "argument invalide", "conseil": conseil},
                                                             ensure_ascii=False),
}


def corrige(cas, rediger):
    question, nom, mauvais, bons, conseil = cas
    appel = {"id": "a1", "type": "function", "function": {"name": nom, "arguments": json.dumps(mauvais)}}
    message, _ = appeler([{"role": "system", "content": CONSIGNE}, {"role": "user", "content": question},
                          {"role": "assistant", "content": "", "tool_calls": [appel]},
                          {"role": "tool", "tool_call_id": "a1", "content": rediger(conseil)}], OUTILS)
    appels = message.get("tool_calls") or []
    if not appels:
        return "abandonne"
    recus = json.loads(appels[0]["function"]["arguments"])
    if recus == mauvais:
        return "répète"
    valides = 1 <= recus.get("lignes", 1) <= 200 if isinstance(recus.get("lignes", 1), int) else False
    return "corrige" if valides and bons.items() <= recus.items() else "autre erreur"


if __name__ == "__main__":
    issues = ("corrige", "autre erreur", "répète", "abandonne")
    print(f"{'message rendu au modèle':30}" + "".join(f"{i:>14}" for i in issues))
    for nom, rediger in MESSAGES.items():
        with concurrent.futures.ThreadPoolExecutor(2) as groupe:
            r = list(groupe.map(lambda c: corrige(c, rediger), CAS))
        print(f"{nom:30}" + "".join(f"{r.count(i):14}" for i in issues), flush=True)
