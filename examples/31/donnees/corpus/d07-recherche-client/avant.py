import sqlite3


def chercher(base, nom):
    return base.execute("SELECT id FROM clients WHERE nom = ?", (nom,)).fetchall()


def base_vide():
    base = sqlite3.connect(":memory:")
    base.execute("CREATE TABLE clients (id INTEGER, nom TEXT)")
    return base
