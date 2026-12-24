"""La mémoire d'un agent, dans un seul fichier SQLite : conversations, missions reprenables, faits datés, effacement.

python3 memoire.py base.sqlite      une opération JSON par ligne en entrée, une réponse JSON par ligne en sortie
"""
import json
import os
import re
import sqlite3
import sys
import urllib.parse
import urllib.request

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (utilisateur TEXT, fil TEXT, numero INTEGER, role TEXT, texte TEXT, jour INTEGER, PRIMARY KEY (utilisateur, fil, numero));
CREATE TABLE IF NOT EXISTS resumes  (utilisateur TEXT, fil TEXT, jusqua INTEGER, texte TEXT, PRIMARY KEY (utilisateur, fil));
CREATE TABLE IF NOT EXISTS faits    (utilisateur TEXT, sujet TEXT, valeur TEXT, source TEXT, debut INTEGER, fin INTEGER, PRIMARY KEY (utilisateur, sujet, debut));
CREATE TABLE IF NOT EXISTS etapes   (utilisateur TEXT, mission TEXT, numero INTEGER, appel TEXT, resultat TEXT, PRIMARY KEY (utilisateur, mission, numero));
"""
TABLES = ("messages", "resumes", "faits", "etapes")


class Refus(Exception):
    pass


def ouvrir(chemin):
    base = sqlite3.connect(chemin, isolation_level=None)         # Chaque instruction est validée aussitôt, sauf « with transaction ».
    base.execute("PRAGMA journal_mode = WAL")
    base.execute("PRAGMA synchronous = FULL")                    # Une ligne validée survit à une coupure de courant.
    base.execute("PRAGMA secure_delete = ON")                    # Effacer remplit de zéros, au lieu de marquer « libre ».
    base.executescript(SCHEMA)
    return base


class Transaction:
    """Tout, ou rien."""

    def __init__(self, base):
        self.base = base

    def __enter__(self):
        self.base.execute("BEGIN IMMEDIATE")

    def __exit__(self, erreur, *_):
        self.base.execute("ROLLBACK" if erreur else "COMMIT")


# ---- Conversations ----

def ecrire(base, d):
    with Transaction(base):
        numero = base.execute("SELECT coalesce(max(numero), 0) + 1 FROM messages WHERE utilisateur = ? AND fil = ?", (d["utilisateur"], d["fil"])).fetchone()[0]
        dernier = base.execute("SELECT jusqua FROM resumes WHERE utilisateur = ? AND fil = ?", (d["utilisateur"], d["fil"])).fetchone()
        numero = max(numero, dernier[0] + 1 if dernier else 1)   # Les messages résumés ont pu être oubliés : on ne réutilise pas leur numéro.
        base.execute("INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?)", (d["utilisateur"], d["fil"], numero, d["role"], d["texte"], d["jour"]))
    return {"numero": numero}


def resumer(base, d):
    base.execute("INSERT INTO resumes VALUES (?, ?, ?, ?) ON CONFLICT DO UPDATE SET jusqua = excluded.jusqua, texte = excluded.texte",
                 (d["utilisateur"], d["fil"], d["jusqua"], d["texte"]))
    return {"resume": True}


def contexte(base, d):
    """Le résumé d'abord, puis les derniers messages entiers qui tiennent dans la place restante."""
    qui = d["utilisateur"], d["fil"]
    resume = base.execute("SELECT jusqua, texte FROM resumes WHERE utilisateur = ? AND fil = ?", qui).fetchone() or (0, "")
    lignes = base.execute("SELECT numero, role, texte FROM messages WHERE utilisateur = ? AND fil = ? AND numero > ? ORDER BY numero DESC", (*qui, resume[0])).fetchall()
    if not lignes and not resume[1]:
        raise Refus("fil inconnu")                               # Même réponse pour le fil d'un autre : ne rien révéler.
    place, gardes = d["octets"] - len(resume[1].encode()), []
    for numero, role, texte in lignes:
        place -= len(texte.encode())
        if place < 0:
            break
        gardes.insert(0, {"numero": numero, "role": role, "texte": texte})
    return {"resume": resume[1], "messages": gardes, "laisses": len(lignes) - len(gardes)}


# ---- Faits datés ----

def retenir(base, d):
    """Un fait n'est jamais écrasé : l'ancien reçoit une date de fin. Un fait arrivé en retard prend sa place dans le passé."""
    qui = d["utilisateur"], d["sujet"]
    with Transaction(base):
        avant = base.execute("SELECT debut, valeur, source FROM faits WHERE utilisateur = ? AND sujet = ? AND debut <= ? ORDER BY debut DESC LIMIT 1", (*qui, d["jour"])).fetchone()
        apres = base.execute("SELECT min(debut) FROM faits WHERE utilisateur = ? AND sujet = ? AND debut > ?", (*qui, d["jour"])).fetchone()[0]
        if avant and avant[1] == d["valeur"]:
            return {"effet": "deja su"}
        if avant and avant[2] == "utilisateur" != d["source"]:
            return {"effet": "refuse"}                           # Une page web ne corrige pas ce que la personne a dit elle-même.
        if avant:
            base.execute("UPDATE faits SET fin = ? WHERE utilisateur = ? AND sujet = ? AND debut = ?", (d["jour"], *qui, avant[0]))
        base.execute("INSERT INTO faits VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT DO UPDATE SET valeur = excluded.valeur, source = excluded.source, fin = excluded.fin",
                     (*qui, d["valeur"], d["source"], d["jour"], apres))
    return {"effet": "remplace" if avant else "nouveau"}


def mots(texte):
    """Les mots d'au moins quatre octets. Les lettres accentuées comptent ; seules les majuscules sans accent sont réduites."""
    return {m for m in re.findall(rb"[a-z0-9\x80-\xff]+", re.sub(rb"[A-Z]", lambda x: x[0].lower(), texte.encode())) if len(m) >= 4}


def rappeler(base, d):
    """Les faits vrais ce jour-là, qui partagent un mot avec la question. Jamais ceux d'un autre utilisateur."""
    question, trouves = mots(d["question"]), []
    for sujet, valeur, source, debut in base.execute("SELECT sujet, valeur, source, debut FROM faits WHERE utilisateur = ? AND debut <= ? AND (fin IS NULL OR fin > ?)",
                                                     (d["utilisateur"], d["jour"], d["jour"])):
        communs = len(question & mots(f"{sujet} {valeur}"))
        if communs:
            trouves.append((-communs, -debut, sujet, {"sujet": sujet, "valeur": valeur, "source": source, "depuis": debut}))
    return {"souvenirs": [t[3] for t in sorted(trouves, key=lambda t: t[:3])[:d["limite"]]]}


# ---- Missions reprenables ----

def appeler(etape, cle):
    requete = urllib.request.Request(f"{os.environ['OUTILS_URL']}/outils/{etape['outil']}", json.dumps(etape["arguments"]).encode(),
                                     {"Content-Type": "application/json", "Idempotency-Key": cle})
    with urllib.request.urlopen(requete, timeout=30) as r:
        return json.load(r)


def mission(base, d):
    """L'intention est écrite AVANT l'action, le résultat APRÈS. Entre les deux, une coupure laisse une étape douteuse : on la redemande, avec la même clé."""
    qui, executees, reprises, resultats = (d["utilisateur"], d["mission"]), 0, 0, []
    for numero, etape in enumerate(d["etapes"], 1):
        appel = json.dumps(etape, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        connue = base.execute("SELECT appel, resultat FROM etapes WHERE utilisateur = ? AND mission = ? AND numero = ?", (*qui, numero)).fetchone()
        if connue and connue[0] != appel:
            raise Refus("cette mission existe déjà, avec d'autres étapes")
        if connue and connue[1] is not None:
            resultats.append(json.loads(connue[1]))
            continue
        if connue:
            reprises += 1
        else:
            base.execute("INSERT INTO etapes VALUES (?, ?, ?, ?, NULL)", (*qui, numero, appel))
        cle = "/".join(urllib.parse.quote(p, safe="") for p in (*qui, str(numero)))     # Sans l'encodage, « a/b » + « c » vaudrait « a » + « b/c ».
        resultat = appeler(etape, cle)
        base.execute("UPDATE etapes SET resultat = ? WHERE utilisateur = ? AND mission = ? AND numero = ?", (json.dumps(resultat, ensure_ascii=False), *qui, numero))
        executees += 1
        resultats.append(resultat)
    return {"resultats": resultats, "executees": executees, "reprises": reprises}


# ---- Oublier et effacer ----

def expirer(base, d):
    """La durée de conservation : les vieux messages partent, pour tout le monde. Les faits et les résumés restent."""
    return {"oublies": base.execute("DELETE FROM messages WHERE jour < ?", (d["jour"] - d["duree"],)).rowcount}


def effacer(base, d):
    """Toutes les tables, puis le journal de SQLite : après cela, le fichier ne contient plus un octet de cette personne."""
    with Transaction(base):
        comptes = {table: base.execute(f"DELETE FROM {table} WHERE utilisateur = ?", (d["utilisateur"],)).rowcount for table in TABLES}
    occupe = base.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0]
    return {"effaces": comptes, "complet": not occupe}           # Un autre programme lit encore ? Le journal garde alors des traces.


OPERATIONS = {f.__name__: f for f in (ecrire, resumer, contexte, retenir, rappeler, mission, expirer, effacer)}


def traiter(base, ligne):
    try:
        demande = json.loads(ligne)
        operation = OPERATIONS.get(demande["op"])
        return operation(base, demande) if operation else {"erreur": "opération inconnue"}
    except Refus as refus:
        return {"erreur": str(refus)}
    except (ValueError, KeyError, TypeError):
        return {"erreur": "demande invalide"}
    except OSError:
        return {"erreur": "outil injoignable"}


if __name__ == "__main__":
    memoire = ouvrir(sys.argv[1])
    for ligne in sys.stdin:
        print(json.dumps(traiter(memoire, ligne), ensure_ascii=False), flush=True)
