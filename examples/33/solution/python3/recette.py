"""La recette d'un projet : chaque exigence a-t-elle une preuve, récente, mesurée sur la version que l'on livre ?
Lit le dossier en JSON sur l'entrée standard. Rend une ligne par exigence, menace et décision, puis le verdict."""
import datetime
import json
import re
import sys

GRAVE = 15                                                     # Vraisemblance x gravité : au-delà, personne ne peut accepter seul.
CALCULS = {"p50", "p95", "max", "min", "somme", "part"}


class Refus(Exception):
    pass


def entier(v, bas, haut):
    return type(v) is int and bas <= v <= haut


def jour(v):
    try:                                                       # « 2027-W03-5 » est aussi une date ISO : nous n'acceptons qu'une écriture.
        return datetime.date.fromisoformat(v) if isinstance(v, str) and re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", v) else None
    except ValueError:
        return None


def texte(v):
    return isinstance(v, str) and v != ""


def texte_ou_rien(v):
    return v is None or isinstance(v, str)


REGLES = {
    "": {"commit": texte, "jour": jour, "validite_jours": lambda v: entier(v, 0, 3650)},
    "preuves": {"id": texte, "commit": texte, "jour": jour, "calcul": lambda v: isinstance(v, str) and v in CALCULS,
                "valeurs": lambda v: isinstance(v, list) and v and all(entier(x, 0, 10**12) for x in v)},
    "exigences": {"id": texte, "bloquante": lambda v: isinstance(v, bool), "sens": lambda v: v in ("max", "min"), "seuil": lambda v: entier(v, 0, 10**15), "preuve": texte_ou_rien},
    "menaces": {"id": texte, "vraisemblance": lambda v: entier(v, 1, 5), "gravite": lambda v: entier(v, 1, 5), "exigence": texte_ou_rien, "acceptee_par": texte_ou_rien},
    "decisions": {"id": texte, "ecartes": lambda v: isinstance(v, list) and all(map(texte, v)), "exigences": lambda v: isinstance(v, list) and all(map(texte, v))}}


def controler(dossier):
    """Le premier défaut arrête tout : un dossier mal rempli ne reçoit pas de note."""
    def champs(objet, regles, ou):
        if not isinstance(objet, dict):
            raise Refus(f"champ invalide : {ou[:-1]}")
        for nom, juste in regles.items():
            if nom not in objet or not juste(objet[nom]):
                raise Refus(f"champ invalide : {ou}{nom}")

    if not isinstance(dossier, dict):
        raise Refus("illisible")
    champs(dossier, REGLES[""], "")
    connus = {}
    for nom in ("preuves", "exigences", "menaces", "decisions"):
        if not isinstance(dossier.get(nom), list):
            raise Refus(f"champ invalide : {nom}")
        connus[nom] = {}
        for i, o in enumerate(dossier[nom]):
            champs(o, REGLES[nom], f"{nom}[{i}].")
            if o["id"] in connus[nom]:
                raise Refus(f"double : {o['id']}")
            for cible in {"exigences": [o.get("preuve")], "menaces": [o.get("exigence")], "decisions": o.get("exigences")}.get(nom, []):
                if cible is not None and cible not in connus["preuves" if nom == "exigences" else "exigences"]:
                    raise Refus(f"inconnu : {cible}")
            connus[nom][o["id"]] = o
    if not dossier["exigences"]:
        raise Refus("aucune exigence")
    return connus


def mesurer(calcul, valeurs):
    v = sorted(valeurs)
    if calcul == "somme":
        return sum(v)
    if calcul == "part":                                       # Pour mille : combien de valeurs ne sont pas nulles.
        return 1000 * sum(x > 0 for x in v) // len(v)
    rang = {"min": 1, "max": len(v), "p50": (len(v) + 1) // 2, "p95": (95 * len(v) + 99) // 100}[calcul]
    return v[rang - 1]


def juger(e, dossier, preuves):
    """L'état d'une exigence, la mesure, et la raison. L'ordre compte : une preuve périmée n'est pas lue."""
    if e["preuve"] is None:
        return "sans preuve", None, "aucune preuve"
    p = preuves[e["preuve"]]
    if p["commit"] != dossier["commit"]:
        return "périmée", None, f"mesurée sur {p['commit']}"
    age = (jour(dossier["jour"]) - jour(p["jour"])).days
    if age < 0:
        return "périmée", None, "datée du futur"
    if age > dossier["validite_jours"]:
        return "périmée", None, f"mesurée il y a {age} jours"
    if p["calcul"] == "p95" and len(p["valeurs"]) < 20:        # Sur cinq mesures, « 95 % » est simplement la plus grande.
        return "sans preuve", None, f"20 mesures au moins, {len(p['valeurs'])} reçues"
    m = mesurer(p["calcul"], p["valeurs"])
    tenue = m <= e["seuil"] if e["sens"] == "max" else m >= e["seuil"]
    return "tenue" if tenue else "manquée", m, f"attendu : {e['seuil']} au {'plus' if e['sens'] == 'max' else 'moins'}"


def recevoir(dossier):
    connus = controler(dossier)
    lignes, reste, etats, refus = [], [], {}, False

    def noter(genre, identifiant, bon, **suite):
        lignes.append({genre: identifiant} | suite)
        if not bon:
            reste.append(identifiant)

    for e in dossier["exigences"]:
        etat, mesure, raison = juger(e, dossier, connus["preuves"])
        etats[e["id"]] = etat
        refus = refus or (etat == "manquée" and e["bloquante"])
        noter("exigence", e["id"], etat == "tenue", etat=etat, mesure=mesure, raison=raison)
    ouvertes = 0
    for m in dossier["menaces"]:
        risque = m["vraisemblance"] * m["gravite"]
        etat = "couverte" if etats.get(m["exigence"]) == "tenue" else "acceptée" if m["acceptee_par"] and risque < GRAVE else "ouverte"
        ouvertes += etat == "ouverte"
        refus = refus or (etat == "ouverte" and risque >= GRAVE)
        noter("menace", m["id"], etat != "ouverte", risque=risque, etat=etat)
    for d in dossier["decisions"]:
        etat = "sans alternative" if not d["ecartes"] else "étayée" if d["exigences"] and all(etats[x] == "tenue" for x in d["exigences"]) else "à revoir"
        noter("decision", d["id"], etat == "étayée", etat=etat)
    verdict = "refusé" if refus else "à compléter" if reste else "recevable"
    lignes.append({"verdict": verdict, "tenues": sum(x == "tenue" for x in etats.values()), "exigences": len(etats), "ouvertes": ouvertes, "reste": reste})
    return lignes


def main():
    try:
        lignes = recevoir(json.loads(sys.stdin.buffer.read()))
    except (ValueError, RecursionError):
        lignes = [{"erreur": "illisible"}]
    except Refus as e:
        lignes = [{"erreur": str(e)}]
    for ligne in lignes:
        print(json.dumps(ligne, ensure_ascii=False))
    sys.exit(2 if "erreur" in lignes[-1] else 0 if lignes[-1]["verdict"] == "recevable" else 1)


if __name__ == "__main__":
    main()
