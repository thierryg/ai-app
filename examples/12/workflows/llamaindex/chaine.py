"""La même chaîne avec LlamaIndex : notre recherche devient un « retriever », la bibliothèque fait le reste.

Même contrat que la solution : une demande JSON par ligne en entrée, une réponse par ligne en sortie.
"""
import json
import os
import re
import sys
import urllib.request

from llama_index.core.query_engine import CitationQueryEngine
from llama_index.core.retrievers import BaseRetriever
from llama_index.core.schema import NodeWithScore, TextNode
from llama_index.llms.openai_like import OpenAILike

ENTETES = {"Content-Type": "application/json", "Authorization": f"Bearer {os.environ['JETON']}"}


class Atelier(BaseRetriever):
    def _retrieve(self, demande):
        corps = json.dumps({"question": demande.query_str, "k": 5, "reclasser": True}).encode()
        requete = urllib.request.Request(os.environ["RECHERCHE_URL"] + "/chercher", corps, ENTETES)
        with urllib.request.urlopen(requete, timeout=90) as r:
            passages = json.load(r)["passages"]
        # Le moteur redécoupe et renomme chaque nœud : notre identifiant voyage dans les métadonnées.
        return [NodeWithScore(score=p["note"], node=TextNode(
            text=f"{p['titre']}\n{p['texte']}", metadata={"id": p["id"]},
            excluded_llm_metadata_keys=["id"])) for p in passages]


modele = OpenAILike(model=os.environ["LLM_MODEL"], api_base=os.environ["LLM_BASE_URL"],
                    api_key="inutile", is_chat_model=True, context_window=8192,
                    max_tokens=500, temperature=0)
moteur = CitationQueryEngine.from_args(index=None, retriever=Atelier(), llm=modele,
                                       citation_chunk_size=512)

for ligne in sys.stdin:
    reponse = moteur.query(json.loads(ligne)["question"])
    texte = str(reponse).strip()
    numeros = {int(n) for n in re.findall(r"\[(\d+)\]", texte)}
    sources = [n.node.metadata["id"] for n in reponse.source_nodes]
    # La bibliothèque ne rend pas de verdict. Notre convention : une réponse sans aucun numéro de source vaut « absent ».
    print(json.dumps({"statut": "complet" if numeros else "absent", "reponse": texte, "passages": sources,
                      "citations": [{"source": sources[n - 1]} for n in sorted(numeros) if 1 <= n <= len(sources)]},
                     ensure_ascii=False), flush=True)
