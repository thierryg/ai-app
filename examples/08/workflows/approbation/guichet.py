"""Une action risquée passe par un guichet : le modèle propose, une personne décide, le programme exécute une fois.

    python3 guichet.py proposer redemarrer_service '{"service": "web"}' "base injoignable depuis 8 h 15"
    python3 guichet.py attente
    python3 guichet.py approuver 1 --par camille       (ou refuser)
    python3 guichet.py executer 1
"""
import argparse
import contextlib
import json
import pathlib
import sqlite3
import subprocess
import sys
import time

ICI = pathlib.Path(__file__).resolve().parent
VALIDITE_S = 600        # Un accord vieux d'une heure porte sur une situation qui a changé.
SERVICES = ("web", "base", "file")

SCHEMA = """
CREATE TABLE IF NOT EXISTS demande (
  id INTEGER PRIMARY KEY, outil TEXT NOT NULL, arguments TEXT NOT NULL, raison TEXT NOT NULL,
  etat TEXT NOT NULL DEFAULT 'attente' CHECK (etat IN ('attente','approuvee','refusee','en_cours','faite','inconnue')),
  par TEXT, cree REAL NOT NULL, decide REAL, resultat TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS une_seule ON demande (outil, arguments) WHERE etat IN ('attente','approuvee','en_cours');
CREATE TABLE IF NOT EXISTS journal (quand REAL NOT NULL, demande INTEGER NOT NULL, fait TEXT NOT NULL);
"""


class Refus(Exception):
    """Le message peut être rendu au modèle ou à la personne."""


def redemarrer_service(service):
    """Un vrai serveur appellerait ici un programme dédié, seul autorisé par sudo pour ces noms précis."""
    return subprocess.run(["echo", "redémarrage simulé de", service], capture_output=True, text=True, check=True).stdout.strip()


def verifier_redemarrage(arguments):
    if not isinstance(arguments, dict) or set(arguments) != {"service"} or arguments["service"] not in SERVICES:
        raise Refus("service attendu, parmi : " + ", ".join(SERVICES))


# Nœud 3 : le risque est écrit ici, par une personne. Le modèle ne peut ni le lire, ni le changer.
OUTILS = {"redemarrer_service": (verifier_redemarrage, redemarrer_service)}


class Guichet:
    def __init__(self, base, horloge=time.time, outils=OUTILS):
        self.horloge, self.outils = horloge, outils
        self.base = sqlite3.connect(base, isolation_level=None, timeout=5)
        self.base.row_factory = sqlite3.Row
        self.base.executescript(SCHEMA)

    @contextlib.contextmanager
    def transaction(self):
        self.base.execute("BEGIN IMMEDIATE")      # Le verrou d'écriture, dès maintenant : deux guichets s'attendent.
        try:
            yield
        except BaseException:
            self.base.execute("ROLLBACK")
            raise
        self.base.execute("COMMIT")

    def noter(self, numero, fait):
        self.base.execute("INSERT INTO journal VALUES (?, ?, ?)", (self.horloge(), numero, fait))

    def lire(self, numero):
        ligne = self.base.execute("SELECT * FROM demande WHERE id = ?", (numero,)).fetchone()
        if not ligne:
            raise Refus("demande inconnue")
        return ligne

    def proposer(self, outil, arguments, raison):
        """Nœuds 1 à 4. Rend toujours un numéro : le modèle ne reçoit jamais le résultat de l'action."""
        if outil not in self.outils:
            raise Refus("outil inconnu")
        self.outils[outil][0](arguments)
        if not raison.strip():
            raise Refus("une raison est exigée : la personne doit pouvoir juger")
        texte = json.dumps(arguments, sort_keys=True, ensure_ascii=False)
        with self.transaction():
            deja = self.base.execute("SELECT id FROM demande WHERE outil = ? AND arguments = ? AND etat IN "
                                     "('attente','approuvee','en_cours')", (outil, texte)).fetchone()
            if deja:                               # Le modèle insiste : même demande, même numéro.
                return deja["id"]
            numero = self.base.execute("INSERT INTO demande (outil, arguments, raison, cree) VALUES (?, ?, ?, ?)",
                                       (outil, texte, raison.strip()[:500], self.horloge())).lastrowid
            self.noter(numero, "proposée")
            return numero

    def attente(self):
        return self.base.execute("SELECT * FROM demande WHERE etat = 'attente' ORDER BY id").fetchall()

    def decider(self, numero, accord, par):
        """Nœud 5. Une seule décision, et une personne nommée."""
        if not par.strip():
            raise Refus("le nom de la personne est exigé")
        with self.transaction():
            etat = self.lire(numero)["etat"]
            if etat != "attente":
                raise Refus(f"décision impossible, la demande est « {etat} »")
            nouveau = "approuvee" if accord else "refusee"
            self.base.execute("UPDATE demande SET etat = ?, par = ?, decide = ? WHERE id = ?",
                              (nouveau, par, self.horloge(), numero))
            self.noter(numero, f"{nouveau} par {par}")

    def executer(self, numero):
        """Nœuds 6 à 8. L'état « en_cours » est enregistré AVANT d'agir : une coupure ne provoque pas une seconde action."""
        with self.transaction():
            d = self.lire(numero)
            if d["etat"] == "faite":
                return d["resultat"]
            if d["etat"] != "approuvee":
                raise Refus(f"exécution impossible, la demande est « {d['etat']} »")
            if self.horloge() - d["decide"] > VALIDITE_S:
                self.base.execute("UPDATE demande SET etat = 'refusee' WHERE id = ?", (numero,))
                self.noter(numero, "accord périmé")
                perime = True
            else:
                self.base.execute("UPDATE demande SET etat = 'en_cours' WHERE id = ?", (numero,))
                self.noter(numero, "en cours")
                perime = False
        if perime:
            raise Refus("accord périmé : proposez de nouveau")
        verifier, agir = self.outils[d["outil"]]
        arguments = json.loads(d["arguments"])      # Les arguments approuvés, relus en base. Jamais ceux du modèle.
        try:
            verifier(arguments)
            resultat, etat = agir(**arguments), "faite"
        except Exception as erreur:                 # L'action a peut-être eu lieu : personne ne réessaie à l'aveugle.
            resultat, etat = f"issue inconnue ({type(erreur).__name__})", "inconnue"
        with self.transaction():
            self.base.execute("UPDATE demande SET etat = ?, resultat = ? WHERE id = ?", (etat, resultat, numero))
            self.noter(numero, etat)
        return resultat


def principal():
    analyseur = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    analyseur.add_argument("--base", default=str(ICI / "guichet.db"))
    commandes = analyseur.add_subparsers(dest="commande", required=True)
    p = commandes.add_parser("proposer")
    p.add_argument("outil")
    p.add_argument("arguments", type=json.loads)
    p.add_argument("raison")
    commandes.add_parser("attente")
    for nom in ("approuver", "refuser", "executer"):
        p = commandes.add_parser(nom)
        p.add_argument("numero", type=int)
        if nom != "executer":
            p.add_argument("--par", required=True)
    o = analyseur.parse_args()
    guichet = Guichet(o.base)
    try:
        if o.commande == "proposer":
            print("demande", guichet.proposer(o.outil, o.arguments, o.raison), "en attente d'une personne")
        elif o.commande == "attente":
            for d in guichet.attente():
                print(f"{d['id']}  {d['outil']} {d['arguments']}  raison : {d['raison']}")
        elif o.commande == "executer":
            print(guichet.executer(o.numero))
        else:
            guichet.decider(o.numero, o.commande == "approuver", o.par)
            print("décision enregistrée")
    except Refus as refus:
        sys.exit(f"refus : {refus}")


if __name__ == "__main__":
    principal()
