"""Banc d'essai de prompts : évaluer une version sur des cas, comparer deux versions, décider."""
import concurrent.futures
import hashlib
import json
import math
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request

FICHIERS = ("consigne.md", "exemples.jsonl", "etiquettes.txt")
SANS_ACCENT = str.maketrans("éèêàùûôîç", "eeeauuoic")
DECISIONS = {"accepter": 0, "refuser": 3, "indecis": 4}


class Usage(Exception):
    """La demande est incorrecte : rien ne doit partir vers le modèle."""


def lire_jsonl(chemin):
    return [json.loads(ligne) for ligne in chemin.read_text(encoding="utf-8").splitlines() if ligne.strip()]


class Prompt:
    """Une version de prompt est un dossier. Son empreinte change dès qu'un octet change."""

    def __init__(self, consigne, etiquettes, exemples=(), empreinte="essai"):
        self.etiquettes, self.exemples, self.empreinte = etiquettes, list(exemples), empreinte
        variables = {"etiquettes": ", ".join(etiquettes)}

        def remplacer(trouve):
            if trouve[1] not in variables:
                raise Usage(f"variable inconnue dans la consigne : {trouve[1]}")
            return variables[trouve[1]]

        self.consigne = re.sub(r"\{\{(\w+)\}\}", remplacer, consigne).strip()

    @classmethod
    def charger(cls, dossier):
        hache = hashlib.sha256()
        for nom in FICHIERS:
            if (dossier / nom).exists():
                octets = (dossier / nom).read_bytes()
                hache.update(f"{nom}\n{len(octets)}\n".encode() + octets)
        exemples = dossier / "exemples.jsonl"
        return cls((dossier / "consigne.md").read_text(encoding="utf-8"),
                   (dossier / "etiquettes.txt").read_text(encoding="utf-8").split(),
                   lire_jsonl(exemples) if exemples.exists() else (), hache.hexdigest()[:12])

    def messages(self, entree):
        messages = [{"role": "system", "content": self.consigne}]
        for exemple in self.exemples:
            messages += [{"role": "user", "content": encadrer(exemple["entree"])},
                         {"role": "assistant", "content": exemple["attendu"]}]
        return messages + [{"role": "user", "content": encadrer(entree)}]

    def interpreter(self, texte):
        """Ramène la réponse à une étiquette connue, ou None. Aucune devinette : une phrase est hors format."""
        mot = texte.strip().strip(".*\"'`«» \n").lower().translate(SANS_ACCENT)
        return mot if mot in self.etiquettes else None


def encadrer(donnees):
    """Entoure les données de balises qu'elles ne peuvent pas refermer elles-mêmes."""
    neutre = re.sub(r"<(/?message>)", r"&lt;\1", donnees, flags=re.IGNORECASE)
    return f"<message>\n{neutre}\n</message>"


def appeler(messages, maximum=16):
    corps = {"model": os.environ.get("LLM_MODEL") or "faux-llm-1", "messages": messages,
             "temperature": 0, "max_completion_tokens": maximum}
    entetes = {"Content-Type": "application/json"}
    if cle := os.environ.get("LLM_API_KEY"):
        entetes["Authorization"] = f"Bearer {cle}"
    requete = urllib.request.Request(os.environ["LLM_BASE_URL"] + "/chat/completions",
                                     json.dumps(corps).encode(), entetes)
    essais = int(os.environ.get("ESSAIS") or 3)
    for essai in range(1, essais + 1):
        try:
            with urllib.request.urlopen(requete, timeout=60) as reponse:
                recu = json.load(reponse)
            return recu["choices"][0]["message"]["content"] or "", recu["usage"]["total_tokens"]
        except urllib.error.HTTPError as erreur:
            if essai == essais or not (erreur.code == 429 or erreur.code >= 500):
                raise
        except OSError:
            if essai == essais:
                raise
        time.sleep(int(os.environ.get("ATTENTE_MS") or 500) / 1000 * 2 ** (essai - 1))


def evaluer(prompt, cas, maximum=16):
    def un(c):
        texte, jetons = appeler(prompt.messages(c["entree"]), maximum)
        obtenu = prompt.interpreter(texte)
        return {"id": c["id"], "attendu": c["attendu"], "obtenu": obtenu, "juste": obtenu == c["attendu"]}, jetons

    # Une exception d'un seul cas remonte : un rapport partiel serait comparé à tort à un rapport complet.
    with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("PARALLELE") or 4)) as groupe:
        resultats = list(groupe.map(un, cas))
    lignes = [ligne for ligne, _ in resultats]
    return {"version": prompt.empreinte, "reussis": sum(x["juste"] for x in lignes), "total": len(lignes),
            "hors_format": sum(x["obtenu"] is None for x in lignes), "jetons": sum(j for _, j in resultats),
            "cas": lignes}


def probabilite(gagnes, perdus):
    """Test des signes : si le changement ne valait rien, quelle chance d'un écart au moins aussi grand ?"""
    n = gagnes + perdus
    terme, total = -n * math.log(2), 0.0
    for k in range(min(gagnes, perdus) + 1):
        total += math.exp(terme)
        terme += math.log(n - k) - math.log(k + 1) if k < n else 0
    return min(1.0, 2 * total)


def comparer(reference, candidat, seuil=0.05):
    avant, apres = ({x["id"]: x for x in rapport["cas"]} for rapport in (reference, candidat))
    if not avant or {i: x["attendu"] for i, x in avant.items()} != {i: x["attendu"] for i, x in apres.items()}:
        raise Usage("les deux rapports ne portent pas sur les mêmes cas")
    gagnes = sorted(i for i in avant if apres[i]["juste"] and not avant[i]["juste"])
    perdus = sorted(i for i in avant if avant[i]["juste"] and not apres[i]["juste"])
    p = probabilite(len(gagnes), len(perdus))
    if len(perdus) > len(gagnes):
        decision = "refuser"     # La charge de la preuve revient au changement : pas besoin d'être significatif.
    elif len(gagnes) > len(perdus) and p <= seuil:
        decision = "accepter"
    else:
        decision = "indecis"
    return {"gagnes": gagnes, "perdus": perdus, "p": round(p, 4), "decision": decision}


def principal():
    match sys.argv[1:]:
        case ["evaluer", dossier, cas] if os.environ.get("LLM_BASE_URL"):
            print(json.dumps(evaluer(Prompt.charger(pathlib.Path(dossier)), lire_jsonl(pathlib.Path(cas))),
                             ensure_ascii=False))
            return 0
        case ["comparer", reference, candidat]:
            rapports = [json.loads(pathlib.Path(x).read_text(encoding="utf-8")) for x in (reference, candidat)]
            resultat = comparer(*rapports, float(os.environ.get("SEUIL") or 0.05))
            print(json.dumps(resultat, ensure_ascii=False))
            return DECISIONS[resultat["decision"]]
    raise Usage("usage : LLM_BASE_URL=… banc evaluer DOSSIER cas.jsonl | banc comparer reference.json candidat.json")


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except (Usage, FileNotFoundError, json.JSONDecodeError) as erreur:
        print(f"erreur : {erreur}", file=sys.stderr)
        sys.exit(2)
    except (OSError, KeyError, TypeError, IndexError) as erreur:
        print(f"erreur : évaluation incomplète, {erreur}", file=sys.stderr)
        sys.exit(1)
