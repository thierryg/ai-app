"""Filtrer après, ou pendant la recherche ? Mesuré dans Qdrant sur 100 000 phrases, avec des groupes de tailles différentes.

docker run … --network cursus-recherche_facade -e QDRANT_API_KEY=… cursus-ia/recherche:1 python3 11/mesures/filtres.py
"""
import os
import time

import numpy as np
from qdrant_client import QdrantClient, models as m

D, K, NOM = 384, 10, "mesure-filtres"
points = np.fromfile("/modeles/tatoeba/phrases.f32", "<f4").reshape(-1, D)
questions = np.fromfile("/modeles/tatoeba/questions.f32", "<f4").reshape(-1, D)[:200]
client = QdrantClient(url="http://qdrant:6333", api_key=os.environ["QDRANT_API_KEY"], timeout=120)
hasard = np.random.default_rng(5).random(len(points))
groupes = np.select([hasard < 0.001, hasard < 0.011, hasard < 0.111], ["0,1 %", "1 %", "10 %"], "reste")

client.delete_collection(NOM)
client.create_collection(NOM, vectors_config=m.VectorParams(size=D, distance=m.Distance.COSINE))
client.create_payload_index(NOM, "groupe", m.PayloadSchemaType.KEYWORD)
debut = time.perf_counter()
client.upload_collection(NOM, vectors=points, payload=[{"groupe": str(g)} for g in groupes], ids=range(len(points)), batch_size=1000, wait=True)
while client.get_collection(NOM).status != m.CollectionStatus.GREEN or client.get_collection(NOM).indexed_vectors_count < 0.9 * len(points):
    time.sleep(0.5)
info = client.get_collection(NOM)
print(f"indexé en {time.perf_counter() - debut:.0f} s, {info.segments_count} segments, {info.config.hnsw_config}")


def demander(q, ef=None, groupe=None, exact=False):
    filtre = m.Filter(must=[m.FieldCondition(key="groupe", match=m.MatchValue(value=groupe))]) if groupe else None
    debut = time.perf_counter()
    trouves = client.query_points(NOM, query=q, limit=K, query_filter=filtre, search_params=m.SearchParams(hnsw_ef=ef, exact=exact), with_payload=False).points
    return [p.id for p in trouves], (time.perf_counter() - debut) * 1000


print(f"{'':<34}{'reçus':>7}{'rappel':>8}{'p50 ms':>8}")
for groupe in (None, "10 %", "1 %", "0,1 %"):
    permis = points if groupe is None else points[groupes == groupe]
    numeros = np.arange(len(points)) if groupe is None else np.flatnonzero(groupes == groupe)
    exacts = [set(numeros[np.argsort(-(permis @ q))[:K]].tolist()) for q in questions]
    essais = [(f"pendant, ef = {ef}", lambda q, ef=ef: demander(q, ef, groupe)) for ef in (16, 64, 128)] + [("exacte", lambda q: demander(q, None, groupe, True))]
    if groupe:
        def apres(q):
            trouves, duree = demander(q, 128)
            return [i for i in trouves if groupes[i] == groupe], duree
        essais.insert(0, ("après, sur les 10 premiers", apres))
    for nom, essai in essais:
        reponses = [essai(q) for q in questions]
        rappel = np.mean([len(set(r) & e) / K for (r, _), e in zip(reponses, exacts)])
        print(f"{'tout' if groupe is None else 'groupe ' + groupe:<14}{nom:<27}{np.mean([len(r) for r, _ in reponses]):>4.1f}{rappel:>9.2f}{np.median([d for _, d in reponses]):>8.1f}", flush=True)
client.delete_collection(NOM)
