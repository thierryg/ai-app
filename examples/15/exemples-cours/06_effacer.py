"""« DELETE » efface-t-il ? On cherche le nom de la personne dans les octets des fichiers."""
import pathlib
import sqlite3
import tempfile

NOM = b"ORNITHORYNQUE"


def traces(dossier):
    return {f.name: n for f in sorted(dossier.iterdir()) if (n := f.read_bytes().count(NOM))}


def essai(titre, reglages, apres):
    with tempfile.TemporaryDirectory() as d:
        dossier = pathlib.Path(d)
        base = sqlite3.connect(dossier / "base", isolation_level=None)
        for reglage in reglages:
            base.execute(f"PRAGMA {reglage}")
        base.execute("CREATE TABLE messages (qui TEXT, texte TEXT)")
        base.executemany("INSERT INTO messages VALUES (?, ?)", [("alice", f"Je suis {NOM.decode()}, message {i}") for i in range(100)] + [("bob", "Bonjour")])
        base.execute("DELETE FROM messages WHERE qui = 'alice'")
        lignes = base.execute("SELECT count(*) FROM messages WHERE qui = 'alice'").fetchone()[0]
        for ordre in apres:
            base.execute(ordre).fetchall()
        print(f"{titre:<34} lignes : {lignes}   traces : {traces(dossier) or 'aucune'}")
        base.close()


essai("DELETE", ["secure_delete = OFF"], [])
essai("DELETE, puis VACUUM", ["secure_delete = OFF"], ["VACUUM"])
essai("secure_delete", ["secure_delete = ON"], [])
essai("secure_delete, journal WAL", ["secure_delete = ON", "journal_mode = WAL"], [])
essai("… et journal vidé", ["secure_delete = ON", "journal_mode = WAL"], ["PRAGMA wal_checkpoint(TRUNCATE)"])
