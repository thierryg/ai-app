"""Adapte le petit modèle avec LoRA.

    python3 entrainer.py --nom lora [--rang 8] [--epoques 4] [--pas 1e-3] [--exemples 600] [--rejeu 150] [--complet]
"""
import argparse
import json
import random
import time

import torch

from commun import APPAREIL, INCONNU, SORTIES, charger, lignes, messages, texte


def jeu(nom, nombre=None, rejeu=0, refus=0):
    """Des couples question, réponse. Seule la réponse compte dans la perte : on n'apprend pas à écrire des journaux."""
    from datasets import Dataset
    couples = [(messages(e["ligne"]), texte(e["fiche"])) for e in lignes(nom)[:nombre]]
    couples += [([{"role": "user", "content": e["question"]}], e["reponse"]) for e in lignes("rejeu.jsonl")[:rejeu]]
    couples += [(messages(e["ligne"]), texte(INCONNU)) for e in lignes("ailleurs.jsonl")[:refus]]
    random.Random(27).shuffle(couples)
    return Dataset.from_list([{"prompt": q, "completion": [{"role": "assistant", "content": r}]} for q, r in couples])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--nom", default="lora")
    p.add_argument("--rang", type=int, default=8)
    p.add_argument("--epoques", type=float, default=4)
    p.add_argument("--pas", type=float, default=1e-3)
    p.add_argument("--graine", type=int, default=27)
    p.add_argument("--exemples", type=int)
    p.add_argument("--jeu", default="varie.jsonl")
    p.add_argument("--rejeu", type=int, default=0, help="nombre de réponses générales du modèle d'origine à mélanger")
    p.add_argument("--refus", type=int, default=0, help="nombre de lignes sans code à mélanger, avec la réponse « aucun »")
    p.add_argument("--complet", action="store_true", help="entraîner tous les poids, sans LoRA")
    a = p.parse_args()
    from peft import LoraConfig
    from trl import SFTConfig, SFTTrainer
    modele, jetons = charger()
    torch.manual_seed(a.graine)                                    # LoRA tire A au hasard : chaque graine est un autre essai.
    total = sum(x.numel() for x in modele.parameters())
    lora = None if a.complet else LoraConfig(r=a.rang, lora_alpha=2 * a.rang, target_modules="all-linear", task_type="CAUSAL_LM")
    reglages = SFTConfig(output_dir=str(SORTIES / a.nom), num_train_epochs=a.epoques, learning_rate=a.pas, per_device_train_batch_size=8,
                         max_length=256, logging_steps=5, eval_strategy="steps", eval_steps=50, per_device_eval_batch_size=32, save_strategy="no", report_to="none",
                         lr_scheduler_type="cosine", warmup_steps=10, use_cpu=APPAREIL == "cpu", seed=a.graine, disable_tqdm=True, bf16=False, fp16=False, gradient_checkpointing=False)
    e = SFTTrainer(model=modele, args=reglages, train_dataset=jeu(a.jeu, a.exemples, a.rejeu, a.refus), eval_dataset={"facile": jeu("facile.jsonl"), "neuve": jeu("validation.jsonl")},
                   processing_class=jetons, peft_config=lora)
    appris = sum(x.numel() for x in e.model.parameters() if x.requires_grad)
    debut = time.perf_counter()
    e.train()
    duree = time.perf_counter() - debut
    e.save_model()
    courbe = {"entrainement": [[h["step"], h["loss"]] for h in e.state.log_history if "loss" in h],
              **{v: [[h["step"], h[f"eval_{v}_loss"]] for h in e.state.log_history if f"eval_{v}_loss" in h] for v in ("facile", "neuve")}}
    (SORTIES / a.nom / "courbe.json").write_text(json.dumps({"reglages": vars(a), "appris": appris, "total": total, "duree_s": round(duree), **courbe}))
    print(f"{a.nom} : {appris:,} paramètres appris sur {total:,}, {duree:.0f} s".replace(",", " "))
    for v in ("facile", "neuve"):
        print(f"validation {v:7}", " ".join(f"{p}:{x:.3f}" for p, x in courbe[v]))


if __name__ == "__main__":
    main()
