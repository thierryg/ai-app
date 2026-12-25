"""Un adaptateur se branche, se débranche, ou se fond dans le modèle.

    python3 scripts/conteneur.py adaptation python3 examples/27/exemples-cours/06_fusionner.py
"""
import os

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer


def main():
    torch.manual_seed(27)
    jetons = AutoTokenizer.from_pretrained(os.environ["MODELE"])
    x = jetons("prod-web1 kernel: eth0: Link is Down", return_tensors="pt")
    base = AutoModelForCausalLM.from_pretrained(os.environ["MODELE"], dtype=torch.float32).eval()
    with torch.no_grad():
        avant = base(**x).logits
        m = get_peft_model(base, LoraConfig(r=4, lora_alpha=8, target_modules="all-linear", task_type="CAUSAL_LM")).eval()
        ecart = lambda y: float((y - avant).abs().max())
        print(f"adaptateur tout neuf          écart {ecart(m(**x).logits):.6f}   B vaut zéro")
        for nom, p in m.named_parameters():                        # Un faux entraînement : B reçoit de petites valeurs.
            if "lora_B" in nom:
                p.normal_(0, 0.02)
        appris = m(**x).logits
        print(f"adaptateur entraîné           écart {ecart(appris):.6f}")
        with m.disable_adapter():
            print(f"adaptateur débranché          écart {ecart(m(**x).logits):.6f}   le modèle d'origine est intact")
        fondu = m.merge_and_unload()
        print(f"fondu, comparé à l'adaptateur écart {float((fondu(**x).logits - appris).abs().max()):.6f}   le même modèle, sans pièce en plus")
        print(f"fondu, comparé à l'origine    écart {ecart(fondu(**x).logits):.6f}   on ne peut plus débrancher")


if __name__ == "__main__":
    main()
