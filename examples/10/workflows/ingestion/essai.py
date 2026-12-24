"""Le scénario complet : dépôt, second dépôt, arrêt brutal, fichier corrompu, capture des changements.

docker compose up -d --build --wait, puis python3 essai.py
"""
import os
import pathlib
import subprocess
import time

ICI = pathlib.Path(__file__).parent


def compose(*arguments, **environnement):
    retour = subprocess.run(["docker", "compose", *arguments], cwd=ICI, capture_output=True, text=True, env=os.environ | environnement)
    if retour.returncode:
        raise SystemExit(retour.stderr or f"échec : {arguments}")
    return retour.stdout.strip()


def ouvrier(*commande):
    return compose("exec", "-T", "ouvrier", *commande)


def sql(requete):
    return compose("exec", "-T", "base", "psql", "-U", "ingestion", "-Atc", requete)


def bilan():
    return sql("SELECT (SELECT count(*) FROM document) || ' documents, ' || (SELECT count(*) FROM fragment) || ' fragments, ' "
               "|| (SELECT count(*) FROM document WHERE etat = 'quarantaine') || ' en quarantaine'")


def attendre(source, version, delai=120):
    fin = time.time() + delai
    while time.time() < fin:
        if sql(f"SELECT 1 FROM document WHERE source = '{source}' AND version = {version}"):
            return time.sleep(1)
        time.sleep(0.5)
    raise SystemExit(f"{source} version {version} n'est pas arrivé")


def principal():
    attendre_pret = time.time() + 60
    while "document" not in sql("SELECT tablename FROM pg_tables WHERE schemaname = 'public'") and time.time() < attendre_pret:
        time.sleep(0.5)
    if sql("SELECT count(*) FROM pg_replication_slots") == "0":
        sql("SELECT pg_create_logical_replication_slot('index', 'test_decoding')")

    print("1. douze documents, dont un PDF à deux colonnes et une page numérisée")
    fichiers = ouvrier("sh", "-c", "ls /depot/*.md /depot/bulletin.pdf /depot/procedure-scan.pdf").split()
    ouvrier("python3", "deposer.py", "1", *fichiers)
    attendre("procedure-scan.pdf", 1)
    print("  ", bilan())

    print("2. les mêmes annonces, renvoyées aussitôt")
    print("  ", ouvrier("python3", "deposer.py", "1", "/depot/astreinte.md"))
    print("  ", bilan())

    print("3. l'ouvrier s'arrête après l'écriture, avant l'accusé")
    compose("up", "-d", "--wait", "ouvrier", TOMBER_APRES_ECRITURE="comptes.md")
    # Depuis un autre conteneur : l'arrêt de l'ouvrier emporterait aussi le déposant.
    compose("run", "--rm", "--no-deps", "-T", "ouvrier", "python3", "deposer.py", "2", "/depot/comptes.md")
    attendre("comptes.md", 2)
    time.sleep(35)                              # Le courtier attend 30 secondes avant de redonner le message.
    print("  ", bilan())
    for ligne in compose("logs", "--no-log-prefix", "ouvrier").splitlines():
        if ligne.startswith("comptes.md"):
            print("  ", ligne)
    compose("up", "-d", "--wait", "ouvrier")

    print("4. un PDF tronqué")
    ouvrier("sh", "-c", "head -c 20000 /depot/bulletin.pdf > /tmp/tronque.pdf && python3 deposer.py 1 /tmp/tronque.pdf")
    attendre("tronque.pdf", 1)
    for ligne in compose("logs", "--no-log-prefix", "ouvrier").splitlines():
        if ligne.startswith("tronque.pdf"):
            print("  ", ligne)
    print("  ", bilan())

    print("5. une phrase ajoutée : que voit un index branché sur la base ?")
    sql("SELECT count(*) FROM pg_logical_slot_get_changes('index', NULL, NULL)")
    ouvrier("sh", "-c", "cp /depot/astreinte.md /tmp/ && echo 'Une phrase ajoutée au compte rendu.' >> /tmp/astreinte.md "
                        "&& python3 deposer.py 2 /tmp/astreinte.md")
    attendre("astreinte.md", 2)
    for ligne in sql("SELECT data FROM pg_logical_slot_get_changes('index', NULL, NULL)").splitlines():
        print("  ", ligne[:110])


if __name__ == "__main__":
    principal()
