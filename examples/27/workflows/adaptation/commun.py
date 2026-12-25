"""Ce que toutes les étapes partagent : la consigne, le modèle, la façon de générer et de noter."""
import json
import os
import pathlib
import re
import sys
import time

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

DONNEES = pathlib.Path(os.environ.get("DONNEES", pathlib.Path(__file__).resolve().parents[2] / "donnees"))
SORTIES = pathlib.Path(os.environ.get("SORTIES", "sorties"))
MODELE = os.environ.get("MODELE", "/opt/modeles/smollm2-135m-instruct")
APPAREIL = "cuda" if torch.cuda.is_available() else "cpu"
COURTE = "Sort one server log line. Reply with one JSON object only."

sys.path.insert(0, str(DONNEES))
from fabriquer import CODES  # noqa: E402

LONGUE = (COURTE + "\ncode is one of:\n" + "\n".join(f"- {c}: {sens}" for c, sens in CODES.items())
          + "\ntarget is the device, path, host, user, service or job, copied from the line."
          + '\nurgency is "none" for code N0, else "high" if the machine name starts with prod-, else "low".')


def lignes(nom):
    return [json.loads(l) for l in (DONNEES / nom).read_text(encoding="utf-8").splitlines()]


def texte(fiche):
    return json.dumps(fiche, ensure_ascii=False)


def messages(ligne, consigne=COURTE, exemples=()):
    m = [{"role": "system", "content": consigne}]
    for e in exemples:
        m += [{"role": "user", "content": e["ligne"]}, {"role": "assistant", "content": texte(e["fiche"])}]
    return m + [{"role": "user", "content": ligne}]


INCONNU = {"code": "X0", "target": "-", "urgency": "none"}          # La réponse à une ligne qu'aucun code ne couvre.


def charger(adaptateur=None, chemin=MODELE):
    torch.manual_seed(27)
    jetons = AutoTokenizer.from_pretrained(chemin, padding_side="left")
    modele = AutoModelForCausalLM.from_pretrained(chemin, dtype=torch.float32)
    if adaptateur:
        from peft import PeftModel
        modele = PeftModel.from_pretrained(modele, adaptateur)
    return modele.to(APPAREIL).eval(), jetons


@torch.no_grad()
def generer(modele, jetons, conversations, maximum=40, lot=16):
    """Rend les réponses, le nombre moyen de jetons lus et la durée par question."""
    reponses, lus, debut = [], 0, time.perf_counter()
    for i in range(0, len(conversations), lot):
        x = jetons.apply_chat_template(conversations[i:i + lot], add_generation_prompt=True, return_tensors="pt", return_dict=True, padding=True).to(APPAREIL)
        lus += int(x["attention_mask"].sum())
        y = modele.generate(**x, max_new_tokens=maximum, do_sample=False, pad_token_id=jetons.pad_token_id)
        reponses += jetons.batch_decode(y[:, x["input_ids"].shape[1]:], skip_special_tokens=True)
    return reponses, lus / len(conversations), (time.perf_counter() - debut) / len(conversations)


def lire(reponse):
    """La fiche contenue dans une réponse, ou None. On tolère du texte autour : la note juge le fond."""
    trouve = re.search(r"\{[^{}]*\}", reponse)
    try:
        fiche = json.loads(trouve[0]) if trouve else None
    except ValueError:
        return None
    return fiche if isinstance(fiche, dict) and set(fiche) == {"code", "target", "urgency"} else None


def noter(exemples, reponses):
    fiches = [lire(r) or {} for r in reponses]
    n = len(exemples)
    juste = lambda cle: sum(f.get(cle) == e["fiche"][cle] for e, f in zip(exemples, fiches)) / n
    return {"lisibles": sum(map(bool, fiches)) / n, "code": juste("code"), "cible": juste("target"), "urgence": juste("urgency"),
            "exactes": sum(f == e["fiche"] for e, f in zip(exemples, fiches)) / n}


def culture(modele, jetons):
    """Quarante questions faciles, sans rapport avec le métier : ce que le modèle ne doit pas oublier."""
    q = lignes("general.jsonl")
    r, _, _ = generer(modele, jetons, [[{"role": "user", "content": x["question"]}] for x in q], 30)
    bons = [bool(re.search(rf"\b({x['attendu']})\b", y.lower())) for x, y in zip(q, r)]
    return sum(bons) / len(q), r
