"""Les mêmes exemples, notés par Ragas 0.4 avec le modèle local. À lancer dans l'image « evaluation » (README de ce dossier)."""
import asyncio
import json
import os
import pathlib

from openai import AsyncOpenAI
from ragas.llms import llm_factory
from ragas.metrics.collections import ContextPrecisionWithReference, Faithfulness

REFERENCE = "Un mot de passe doit compter au moins 14 caractères."


async def principal():
    client = AsyncOpenAI(base_url=os.environ["LLM_BASE_URL"], api_key="sans-cle", timeout=600)
    llm = llm_factory(os.environ.get("LLM_MODEL") or "4b-q4_k_m", client=client, temperature=0, max_tokens=1500)
    fidelite, precision = Faithfulness(llm=llm), ContextPrecisionWithReference(llm=llm)
    print(f"{'réponse':<34}{'fidélité':>9}{'précision':>11}")
    for x in map(json.loads, pathlib.Path(__file__).with_name("exemples.jsonl").read_text("utf-8").splitlines()):
        f = await fidelite.ascore(user_input=x["question"], response=x["reponse"], retrieved_contexts=x["extraits"])
        p = await precision.ascore(user_input=x["question"], reference=REFERENCE, retrieved_contexts=x["extraits"])
        print(f"{x['nom']:<34}{f.value:>9.2f}{p.value:>11.2f}", flush=True)


asyncio.run(principal())
