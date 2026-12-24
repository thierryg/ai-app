"""Certaines questions ne sont pas des recherches, mais des calculs. Le catalogue est un tableau : interrogeons-le comme un tableau."""
import re
import sqlite3

from commun import lire

base = sqlite3.connect(":memory:")
base.execute("CREATE TABLE piece (reference TEXT PRIMARY KEY, nom TEXT, jours INTEGER)")
for f in lire("structure.jsonl"):
    if f["source"] == "catalogue.csv":
        nom, reference, jours = re.match(r"(.+?), référence (\S+?)\. .* (\d+) jours", f["texte"]).groups()
        base.execute("INSERT INTO piece VALUES (?, ?, ?)", (reference, nom, int(jours)))

print("Combien de claviers sont livrés en moins de quatre jours ?")
total, = base.execute("SELECT count(*) FROM piece").fetchone()
bons, = base.execute("SELECT count(*) FROM piece WHERE nom LIKE 'Clavier%' AND jours < 4").fetchone()
claviers, = base.execute("SELECT count(*) FROM piece WHERE nom LIKE 'Clavier%'").fetchone()
print(f"   SQL : {bons} claviers sur {claviers}, exact, {total} lignes lues")
print(f"   RAG : 5 passages lus. Au mieux, 5 claviers sur {claviers} : le compte ne peut pas être juste, sauf par chance.")

base.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION)
                    else sqlite3.SQLITE_DENY)
try:
    base.execute("DELETE FROM piece")
except sqlite3.DatabaseError as erreur:
    print("\nSi le modèle écrit la requête, la base refuse tout sauf la lecture :", erreur)
