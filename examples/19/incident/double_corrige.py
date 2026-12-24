"""Un webhook reçu deux fois ne crée qu'un dossier. python3 double_corrige.py

Trois changements :
1. on range le document et l'on répond tout de suite : l'expéditeur n'a plus de raison de renvoyer ;
2. la clé est celle du document, et non celle de l'envoi ;
3. la base refuse elle-même le second : PRIMARY KEY, et non « je regarde, puis j'écris ».
"""
import queue
import sqlite3
import threading
import time

from double import modele

BASE, VERROU, A_FAIRE = sqlite3.connect(":memory:", check_same_thread=False), threading.Lock(), queue.Queue()
BASE.execute("CREATE TABLE recus (id TEXT PRIMARY KEY)")
BASE.execute("CREATE TABLE dossiers (id TEXT PRIMARY KEY, montant REAL)")


def recevoir(envoi, document):
    with VERROU, BASE:
        nouveau = BASE.execute("INSERT INTO recus VALUES (?) ON CONFLICT DO NOTHING", (document["id"],)).rowcount
    if nouveau:
        A_FAIRE.put(document)
    print(f"envoi {envoi} : 202, " + ("rangé" if nouveau else "déjà reçu"))


def ouvrier():
    while True:
        document = A_FAIRE.get()
        champs = modele(document["texte"])
        with VERROU, BASE:                                       # Seconde barrière : elle tient même si l'ouvrier est relancé.
            BASE.execute("INSERT INTO dossiers VALUES (?, ?) ON CONFLICT DO NOTHING", (document["id"], champs["montant"]))
        A_FAIRE.task_done()


if __name__ == "__main__":
    threading.Thread(target=ouvrier, daemon=True).start()
    document, debut = {"id": "d-114", "texte": "FACTURE 2026-114 …"}, time.monotonic()
    recevoir("e-1", document)
    print(f"réponse en moins d'une seconde : {time.monotonic() - debut < 1}")
    recevoir("e-2", document)                                    # Un réseau peut doubler un message, même quand tout va bien.
    A_FAIRE.join()
    print(BASE.execute("SELECT count(*) FROM dossiers").fetchone()[0], "dossier pour 1 facture")
