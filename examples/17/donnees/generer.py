"""Fabrique huit nuits de garde : six services, un journal chacun, une vérité connue. Toujours les mêmes, la graine est fixe.
Les quatre premières servent aux réglages. Les quatre dernières, gardées de côté, servent à la mesure.

    python3 generer.py        écrit nuits.json
"""
import json
import pathlib
import random

SERVICES = ["boutique", "api", "base", "cache", "paie", "courriel"]
BRUIT = ["requête traitée en {n} ms", "sauvegarde incrémentale terminée", "disque à {p} %, seuil d'alerte 90 %", "certificat valable encore {j} jours",
         "mémoire libérée : {n} Mo", "connexion de l'équipe de garde acceptée", "tâche planifiée {n} terminée", "nouvel essai réussi après {n} ms",
         "file d'attente : {p} messages", "réponse 200 en {n} ms", "configuration relue, aucun changement", "latence réseau {n} ms"]
# cause → ce que le journal en dit. Jamais le mot de la catégorie : il faut comprendre, pas chercher.
CAUSES = {"disque": ["écriture impossible : plus un octet libre sur le volume", "impossible d'enregistrer, le volume de données est saturé"],
          "certificat": ["poignée de main TLS refusée, la date de validité est dépassée", "les clients rejettent notre identité : elle a expiré à minuit"],
          "memoire": ["processus tué par le noyau, code 137", "allocation refusée, le tas a atteint sa limite, arrêt"],
          "acces": ["identifiants rejetés, le mot de passe technique a été changé hier", "opération interdite pour ce compte depuis la nouvelle politique"]}
SUITES = ["{autre} ne répond pas, demandes en échec", "abandon : aucune réponse de {autre}"]
# nuit → (service → cause propre, ou « <service » : il subit la panne de cet autre)
NUITS = [{"base": "disque", "api": "<base", "boutique": "<api", "paie": "certificat"},
         {"cache": "memoire", "api": "<cache", "boutique": "<api", "courriel": "acces"},
         {"api": "certificat", "boutique": "<api", "paie": "<base", "base": "memoire"},
         {"base": "acces", "api": "<base", "paie": "<base", "courriel": "disque"},
         {"paie": "memoire", "courriel": "<paie", "base": "certificat"},
         {"base": "certificat", "paie": "<base", "api": "<base", "courriel": "disque"},
         {"api": "acces", "boutique": "<api", "base": "disque", "courriel": "memoire"},
         {"cache": "acces", "api": "<cache", "courriel": "certificat"}]


def heure(secondes):
    return f"{secondes // 3600:02}:{secondes // 60 % 60:02}:{secondes % 60:02}"


def nuit(n, pannes):
    alea, debut, retard = random.Random(n), {}, {}

    def commence(service):
        cause = pannes[service]
        if service not in debut:
            debut[service] = commence(cause[1:]) + alea.randint(20, 90) if cause.startswith("<") else alea.randint(5000, 12000)
        return debut[service]

    journaux, verite = {}, {}
    for service in SERVICES:
        moments = sorted(alea.sample(range(600, 18000), 55))
        lignes = [(t, alea.choice(BRUIT).format(n=alea.randint(3, 900), p=alea.randint(20, 79), j=alea.randint(20, 300))) for t in moments]
        if service in pannes:
            t, cause = commence(service), pannes[service]
            textes = [s.format(autre=cause[1:]) for s in SUITES] if cause.startswith("<") else CAUSES[cause]
            lignes += [(t, textes[n % 2]), (t + 7, textes[1 - n % 2])]
            verite[service] = {"cause": "dependance" if cause.startswith("<") else cause, "depuis": heure(t), "a_cause_de": cause[1:] if cause.startswith("<") else None}
        else:
            verite[service] = {"cause": "aucune", "depuis": None, "a_cause_de": None}
        journaux[service] = "\n".join(f"{heure(t)} {texte}" for t, texte in sorted(lignes))
    return {"journaux": journaux, "verite": verite, "premiere": min(debut, key=debut.get)}


if __name__ == "__main__":
    nuits = [nuit(n if n < 4 else n + 200, p) for n, p in enumerate(NUITS)]
    (pathlib.Path(__file__).parent / "nuits.json").write_text(json.dumps(nuits, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(nuits), "nuits,", sum(len(j) for n in nuits for j in n["journaux"].values()), "caractères")
