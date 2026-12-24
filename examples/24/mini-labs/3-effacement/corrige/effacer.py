"""Effacer une personne partout, et pouvoir le prouver sans garder qui elle était."""
import datetime
import hashlib
import hmac

CONSERVER = {"facture": "obligation comptable"}                 # Article 17(3) : certains documents doivent rester.


def empreinte(cle, client):
    """Un simple SHA-256 de « C-101 » se devine en essayant tous les numéros. Avec une clé secrète, non."""
    return hmac.new(cle, client.encode(), hashlib.sha256).hexdigest()


def effacer(db, client, cle):
    """Rend {endroit: nombre}. Tout ou rien : une panne au milieu n'efface pas la moitié."""
    with db:                                                    # Une transaction.
        existe = db.execute("SELECT 1 FROM clients WHERE id = ?", (client,)).fetchone()
        fait = {"cache": db.execute("DELETE FROM cache WHERE fragment IN (SELECT id FROM fragments WHERE client = ?)", (client,)).rowcount}
        fait["fragments"] = db.execute("DELETE FROM fragments WHERE client = ?", (client,)).rowcount
        garder = tuple(CONSERVER)
        fait["documents"] = db.execute(f"DELETE FROM documents WHERE client = ? AND genre NOT IN ({','.join('?' * len(garder))})", (client, *garder)).rowcount
        fait["conservés"] = db.execute("SELECT count(*) FROM documents WHERE client = ?", (client,)).fetchone()[0]
        fait["clients"] = db.execute("DELETE FROM clients WHERE id = ?", (client,)).rowcount
        if existe:
            db.execute("INSERT OR IGNORE INTO effacements VALUES (?, ?)", (empreinte(cle, client), datetime.date.today().isoformat()))
    return fait


def rejouer(db, cle):
    """Après une restauration, la sauvegarde ramène les personnes effacées. On relit la liste, et on recommence."""
    connus = {e for e, in db.execute("SELECT empreinte FROM effacements")}
    revenus = [c for c, in db.execute("SELECT id FROM clients").fetchall() if empreinte(cle, c) in connus]
    for client in revenus:
        effacer(db, client, cle)
    return revenus
