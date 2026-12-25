"""Un relecteur : il lit une modification, interroge un modèle fichier par fichier, et ne garde que les remarques vérifiables.

    git diff main | REGLES=relecture.json LLM_BASE_URL=… LLM_MODEL=… python3 relecteur.py

Code de sortie : 0 rien de bloquant, 1 bloquant ou relecture incomplète, 2 modification illisible.
"""
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.request

GRAVITES = ("bloquant", "important", "mineur")
SECRETS = ("secret", "token", "password", "motdepasse", "mot_de_passe", "api_key", "cle_api")


class Illisible(Exception):
    pass


# ---- Lire la modification ----
def lire(texte):
    """Rend [(fichier, lignes)]. Une ligne : (signe, numéro dans la nouvelle version, texte). Les compteurs de « @@ » décident, pas l'apparence des lignes."""
    fichiers, lignes, ancien, nouveau, numero = [], None, 0, 0, 0
    for n, l in enumerate(texte.split("\n"), 1):
        if ancien > 0 or nouveau > 0:
            signe, reste = l[:1], l[1:]
            if signe == "\\":                                      # « \ No newline at end of file »
                continue
            if signe not in ("+", "-", " ") or signe == "+" and not nouveau or signe == "-" and not ancien:
                raise Illisible(f"ligne {n} : modification coupée")
            ancien, nouveau = ancien - (signe != "+"), nouveau - (signe != "-")
            if lignes is not None:
                lignes.append((signe, 0 if signe == "-" else numero, reste))
            numero += signe != "-"
        elif l.startswith("+++ "):
            nom = l[4:].split("\t")[0]
            lignes = None if nom == "/dev/null" else []            # Un fichier supprimé n'a plus rien à relire.
            if lignes is not None:
                fichiers.append((nom.removeprefix("b/"), lignes))
        elif m := re.match(r"@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", l):
            if lignes is None and not fichiers and "+++ " not in texte:
                raise Illisible(f"ligne {n} : aucun nom de fichier")
            ancien, numero, nouveau = int(m[1] or 1), int(m[2]), int(m[3] or 1)
    if ancien > 0 or nouveau > 0:
        raise Illisible("modification coupée")
    return fichiers


def masquer(texte):
    """Rend (texte, vrai si un secret a été caché). Ce qui part chez un fournisseur ne revient pas."""
    bas = "".join(c.lower() if c.isascii() else c for c in texte)     # « İ » en minuscule compte deux lettres : les places seraient décalées.
    places = [i + len(s) for s in SECRETS if (i := bas.find(s)) >= 0]
    if not places:
        return texte, False
    debut = min(places)
    while debut < len(texte) and texte[debut] not in "=:":
        debut += 1
    debut += 1
    while debut < len(texte) and texte[debut] == " ":
        debut += 1
    if debut >= len(texte) or texte[debut] not in "\"'":
        return texte, False
    fin = texte.find(texte[debut], debut + 1)
    if fin - debut - 1 < 8:
        return texte, False
    return texte[:debut + 1] + "***" + texte[fin:], True


def ignore(nom, motifs):
    return any(nom.endswith(m[1:]) if m.startswith("*") else nom.startswith(m[:-1]) if m.endswith("*") else nom == m for m in motifs)


# ---- Interroger ----
def demander(regles, nom, lignes):
    """Rend (remarques brutes, None), ou (None, raison). Un second essai si le serveur est occupé, jamais trois."""
    montrees = "\n".join(f"{s} {n or '':>4}| {t}" for s, n, t in lignes)
    corps = json.dumps({"model": os.environ.get("LLM_MODEL", "faux-llm-1"), "temperature": 0, "max_tokens": regles["jetons"],
                        "response_format": {"type": "json_schema", "json_schema": {"name": "revue", "strict": True, "schema": regles["schema"]}},
                        "messages": [{"role": "system", "content": regles["consigne"]}, {"role": "user", "content": f"Fichier : {nom}\n{montrees}"}]}).encode()
    entetes = {"Content-Type": "application/json"}
    if os.environ.get("LLM_API_KEY"):
        entetes["Authorization"] = "Bearer " + os.environ["LLM_API_KEY"]
    for essai in (1, 2):
        demander.appels += 1
        try:
            with urllib.request.urlopen(urllib.request.Request(os.environ["LLM_BASE_URL"] + "/chat/completions", corps, entetes), timeout=120) as r:
                choix = json.load(r)["choices"][0]
        except urllib.error.HTTPError as e:
            e.close()
            raison = f"HTTP {e.code}"
            if e.code != 429 and e.code < 500:
                return None, raison
            continue
        except OSError:
            raison = "serveur injoignable"
            continue
        except (ValueError, LookupError, TypeError):
            return None, "réponse illisible"
        if choix.get("finish_reason") != "stop":
            return None, "réponse coupée"
        try:
            remarques = json.loads(choix["message"]["content"])["remarques"]
            assert isinstance(remarques, list)
            return remarques, None
        except (ValueError, LookupError, TypeError, AssertionError):
            return None, "réponse illisible"
    return None, raison


demander.appels = 0


# ---- Vérifier : une remarque se mérite ----
def verifier(regles, r, visibles):
    """Rend (numéro de ligne corrigé, None), ou (numéro annoncé, raison de l'écarter)."""
    ligne = r.get("ligne") if isinstance(r, dict) else None
    ligne = ligne if isinstance(ligne, int) and not isinstance(ligne, bool) else 0
    if not ligne or not all(isinstance(r.get(c), str) for c in ("citation", "probleme", "scenario", "gravite")) or r["gravite"] not in GRAVITES:
        return ligne, "mal formée"
    if not r["scenario"].strip():                                  # « Ce serait mieux autrement » n'est pas un défaut.
        return ligne, "sans scénario"
    citation = r["citation"].strip()
    places = [n for n, t in visibles if citation and citation in t]
    if ligne not in places:                                        # Les modèles comptent mal, mais recopient bien : la citation corrige le numéro.
        if len(places) != 1:
            return ligne, "citation ambiguë" if places else "citation introuvable"
        ligne = places[0]
    if GRAVITES.index(r["gravite"]) > GRAVITES.index(regles["gravite_min"]):
        return ligne, "sous le seuil"
    return ligne, None


def relire(regles, texte):
    gardees, ecartees, non_relus = [], [], []
    for nom, lignes in lire(texte):
        if ignore(nom, regles["ignorer"]):
            continue
        propres = []
        for signe, numero, t in lignes:
            t, secret = masquer(t)
            propres.append((signe, numero, t))
            if secret and signe == "+":                            # Une règle suffit : on ne demande pas à un modèle ce qu'un programme sait.
                gardees.append({"fichier": nom, "ligne": numero, "gravite": "bloquant", "probleme": "secret écrit dans le code", "scenario": "quiconque lit le dépôt peut s'en servir", "source": "regle"})
        if not any(s == "+" or s == "-" for s, _, _ in propres):
            continue
        remarques, raison = demander(regles, nom, propres)
        if raison:
            non_relus.append({"fichier": nom, "raison": raison})
            continue
        visibles = [(n, t) for s, n, t in propres if s != "-"]
        for r in remarques:
            ligne, raison = verifier(regles, r, visibles)
            if raison:
                ecartees.append({"fichier": nom, "ligne": ligne, "raison": raison})
            else:
                gardees.append({"fichier": nom, "ligne": ligne, "gravite": r["gravite"], "probleme": r["probleme"], "scenario": r["scenario"], "source": "modele"})
    remarques, vues = [], set()
    for r in sorted(gardees, key=lambda r: (GRAVITES.index(r["gravite"]), r["fichier"], r["ligne"])):
        place = (r["fichier"], r["ligne"])
        raison = "doublon" if place in vues else "au-delà du maximum" if len(remarques) >= regles["maximum"] and r["gravite"] != "bloquant" else None
        vues.add(place)
        if raison:
            ecartees.append({"fichier": r["fichier"], "ligne": r["ligne"], "raison": raison})
        else:
            remarques.append(r)
    verdict = "bloquer" if any(r["gravite"] == "bloquant" for r in remarques) else "incomplet" if non_relus else "commenter" if remarques else "rien"
    return {"verdict": verdict, "remarques": remarques, "ecartees": ecartees, "non_relus": non_relus, "appels": demander.appels}


def main():
    regles = json.loads(pathlib.Path(os.environ["REGLES"]).read_text(encoding="utf-8"))
    try:
        r = relire(regles, sys.stdin.buffer.read().decode("utf-8", "replace"))
    except Illisible as e:
        print(e, file=sys.stderr)
        sys.exit(2)
    print(json.dumps(r, ensure_ascii=False))
    sys.exit(r["verdict"] in ("bloquer", "incomplet"))


if __name__ == "__main__":
    main()
