"""L'ouvrier : prendre un message, extraire, contrôler, découper, écrire, puis seulement acquitter."""
import asyncio
import hashlib
import json
import os
import pathlib
import time

import psycopg
from nats.errors import TimeoutError as Attente
from nats.js.api import AckPolicy, ConsumerConfig

import commun
import ingerer

ESSAIS = 3
SCHEMA = """
CREATE TABLE IF NOT EXISTS document (
    source text PRIMARY KEY, version bigint NOT NULL, empreinte text NOT NULL, chaine text NOT NULL,
    etat text NOT NULL CHECK (etat IN ('indexe', 'quarantaine')), motif text, traite_le timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS fragment (
    id text PRIMARY KEY, source text NOT NULL REFERENCES document ON DELETE CASCADE,
    titre text NOT NULL, debut int NOT NULL, fin int NOT NULL, texte text NOT NULL);
"""
convertisseur = None


def docling(chemin):
    global convertisseur
    if convertisseur is None:  # Quelques secondes de chargement, une seule fois par processus.
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions, TesseractCliOcrOptions
        from docling.document_converter import DocumentConverter, PdfFormatOption
        options = PdfPipelineOptions(do_ocr=True, do_table_structure=True)
        options.ocr_options = TesseractCliOcrOptions(lang=["fra"])
        convertisseur = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)})
    return convertisseur.convert(chemin).document.export_to_markdown()


def transformer(message):
    """Renvoie (motif de refus ou None, fragments)."""
    octets = pathlib.Path(message["chemin"]).read_bytes()
    if hashlib.sha256(octets).hexdigest() != message["empreinte"]:
        raise ValueError("le fichier a changé depuis son annonce")
    source = message["source"]
    if source.endswith(".pdf"):
        octets, source = docling(message["chemin"]).encode(), source + ".md"
    try:
        document = ingerer.preparer(source, octets)
    except ingerer.Refus as refus:
        return refus.motif, []
    document["source"] = message["source"]
    return None, ingerer.decouper(document)


def ecrire(base, message, motif, fragments):
    """Tout dans une transaction. La version empêche un message ancien ou rejoué d'agir."""
    with base.transaction():
        nouveau = base.execute(
            """INSERT INTO document (source, version, empreinte, chaine, etat, motif) VALUES (%s, %s, %s, %s, %s, %s)
               ON CONFLICT (source) DO UPDATE SET version = excluded.version, empreinte = excluded.empreinte,
                   chaine = excluded.chaine, etat = excluded.etat, motif = excluded.motif, traite_le = now()
               WHERE excluded.version > document.version RETURNING source""",
            (message["source"], message["version"], message["empreinte"], ingerer.CHAINE,
             "quarantaine" if motif else "indexe", motif)).fetchone()
        if not nouveau:
            return "déjà fait"
        # On n'efface que ce qui a disparu : un fragment inchangé garde sa ligne, et son vecteur au chapitre 11.
        base.execute("DELETE FROM fragment WHERE source = %s AND id <> ALL(%s)", (message["source"], [f["id"] for f in fragments]))
        for f in fragments:
            base.execute("""INSERT INTO fragment (id, source, titre, debut, fin, texte) VALUES (%(id)s, %(source)s, %(titre)s,
                            %(debut)s, %(fin)s, %(texte)s) ON CONFLICT (id) DO UPDATE SET debut = excluded.debut, fin = excluded.fin
                            WHERE (fragment.debut, fragment.fin) <> (excluded.debut, excluded.fin)""", f)
    return f"quarantaine : {motif}" if motif else f"{len(fragments)} fragments"


async def traiter(recu, base):
    message, essai, debut = json.loads(recu.data), recu.metadata.num_delivered, time.perf_counter()
    travail = asyncio.create_task(asyncio.to_thread(transformer, message))
    while not (await asyncio.wait({travail}, timeout=10))[0]:
        await recu.in_progress()  # « Je travaille encore » : sans cela, le message serait redonné à un autre.
    try:
        motif, fragments = travail.result()
    except Exception as erreur:
        if essai < ESSAIS:
            print(f"{message['source']:<24}essai {essai} : {type(erreur).__name__}, nouvel essai", flush=True)
            return await recu.nak(delay=2 ** essai)
        motif, fragments = "extraction", []
    bilan = ecrire(base, message, motif, fragments)
    if os.environ.get("TOMBER_APRES_ECRITURE") == message["source"] and essai == 1:
        print(f"{message['source']:<24}essai {essai} : écrit, puis arrêt brutal", flush=True)
        os._exit(1)
    await recu.ack_sync()
    print(f"{message['source']:<24}essai {essai} : {bilan}, {time.perf_counter() - debut:.2f} s", flush=True)


async def principal():
    _, js = await commun.connecter()
    abonnement = await js.pull_subscribe(commun.SUJET, durable=commun.CONSOMMATEUR, stream=commun.FLUX,
                                         config=ConsumerConfig(ack_policy=AckPolicy.EXPLICIT, ack_wait=30, max_ack_pending=8))
    with psycopg.connect(os.environ["BASE_URL"], autocommit=True) as base:
        base.execute(SCHEMA)
        print("prêt", flush=True)
        while True:
            try:
                [recu] = await abonnement.fetch(1, timeout=20)
            except Attente:
                continue
            await traiter(recu, base)


if __name__ == "__main__":
    asyncio.run(principal())
