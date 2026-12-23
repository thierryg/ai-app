"""Chargement du petit modèle réel fourni par l'image cursus-ia/ia:1."""
import os

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from transformers.utils import logging

logging.set_verbosity_error()
logging.disable_progress_bar()
CHEMIN = os.environ["MODELE"]


def charger(attention="sdpa"):
    torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS", "2")))
    modele = AutoModelForCausalLM.from_pretrained(CHEMIN, dtype=torch.float32, attn_implementation=attention)
    return AutoTokenizer.from_pretrained(CHEMIN), modele.eval()
