"""Télécharge les trois modèles du chapitre, à une révision figée, dans le volume (4,8 Go). Seule étape qui demande Internet.

docker run --rm -i -v cursus-modeles:/modeles cursus-ia/recherche:1 python3 - < examples/11/mesures/telecharger.py
"""
from huggingface_hub import snapshot_download

MODELES = {"BAAI/bge-m3": "5617a9f61b028005a4858fdac845db406aefb181",
           "BAAI/bge-reranker-v2-m3": "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e",
           "intfloat/multilingual-e5-small": "614241f622f53c4eeff9890bdc4f31cfecc418b3"}
for depot, revision in MODELES.items():
    snapshot_download(depot, revision=revision, local_dir="/modeles/" + depot.split("/")[1],
                      ignore_patterns=["onnx/*", "openvino/*", "imgs/*", "*.jpg"] + (["pytorch_model.bin"] if "e5" in depot else []))
    print(depot, flush=True)
