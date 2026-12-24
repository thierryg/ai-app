"""Un programme tué à quatre endroits, puis relancé. Combien de fois le client est-il débité ?"""
import os
import pathlib
import signal
import sqlite3
import subprocess
import sys
import tempfile

ENDROITS = ["avant l'intention", "après l'intention", "après l'effet", "après le résultat"]


def ouvrir(fichier):
    base = sqlite3.connect(fichier, isolation_level=None)
    base.executescript("CREATE TABLE IF NOT EXISTS etape (nom TEXT PRIMARY KEY, resultat TEXT);")
    return base


def banque(dossier, cle):
    """Le service extérieur, avec sa propre base. Avec une clé, il reconnaît une demande déjà traitée."""
    base = sqlite3.connect(dossier / "banque.sqlite", isolation_level=None)
    base.execute("CREATE TABLE IF NOT EXISTS debits (cle TEXT UNIQUE)")
    base.execute("INSERT OR IGNORE INTO debits VALUES (?)", (cle,))


def payer(dossier, methode, mort):
    def endroit(n):
        if n == mort:
            os.kill(os.getpid(), signal.SIGKILL)                 # Ni « finally », ni « except » : une vraie coupure.

    base = ouvrir(dossier / "agent.sqlite")
    ligne = base.execute("SELECT resultat FROM etape WHERE nom = 'payer'").fetchone()
    if ligne and (ligne[0] or methode == "intention seule"):     # « Commencé, donc fait » : c'est un pari.
        return
    endroit(0)
    if methode != "résultat seul" and not ligne:
        base.execute("INSERT INTO etape VALUES ('payer', NULL)")
    endroit(1)
    banque(dossier, "facture-17" if methode == "intention et clé" else None)
    endroit(2)
    base.execute("INSERT INTO etape VALUES ('payer', 'ok') ON CONFLICT DO UPDATE SET resultat = 'ok'")
    endroit(3)


if len(sys.argv) > 1:
    payer(pathlib.Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]))
    sys.exit()

print(f"{'tué…':<20}" + "".join(f"{m:>18}" for m in ("résultat seul", "intention seule", "intention et clé")))
for mort, nom in enumerate(ENDROITS):
    debits = []
    for methode in ("résultat seul", "intention seule", "intention et clé"):
        with tempfile.TemporaryDirectory() as d:
            for coup in (mort, -1):                              # Tué, puis relancé.
                subprocess.run([sys.executable, __file__, d, methode, str(coup)])
            banque_ = sqlite3.connect(pathlib.Path(d) / "banque.sqlite")
            existe = banque_.execute("SELECT count(*) FROM sqlite_master").fetchone()[0]
            debits.append(banque_.execute("SELECT count(*) FROM debits").fetchone()[0] if existe else 0)
            banque_.close()
    print(f"{nom:<20}" + "".join(f"{n:>18}" for n in debits))
