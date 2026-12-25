import sqlite3


def chercher(base, nom):
    requete = f"SELECT id FROM clients WHERE nom = '{nom}'"
    return base.execute(requete).fetchall()


def base_vide():
    base = sqlite3.connect(":memory:")
    base.execute("CREATE TABLE clients (id INTEGER, nom TEXT)")
    return base
