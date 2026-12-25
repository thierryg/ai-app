"""DPO : apprendre à dire « aucun de ces codes », à partir des erreurs du modèle lui-même.

    python3 preferer.py --depart sobre --nom prefere [--epoques 3] [--pas 1e-4]

Pour chaque ligne qu'aucun code ne couvre, on demande sa réponse au modèle : c'est la réponse rejetée.
La réponse choisie est écrite par la maison. Des lignes connues s'y mêlent, sinon il apprendrait à tout refuser.

Cet essai échoue, et le cours explique pourquoi : DPO trie entre des réponses que le modèle sait déjà produire.
Montrez d'abord des refus : entrainer.py --refus 40. Puis mesurez avec probabilite.py.
"""
import argparse
import json

from commun import APPAREIL, INCONNU, SORTIES, charger, generer, lignes, messages, texte


def paires(modele, jetons, connues):
    ailleurs, metier = lignes("ailleurs.jsonl"), lignes("varie.jsonl")[:connues]
    fautes, _, _ = generer(modele, jetons, [messages(e["ligne"]) for e in ailleurs])
    p = [(e["ligne"], texte(INCONNU), f) for e, f in zip(ailleurs, fautes) if f != texte(INCONNU)]   # Déjà juste : rien à préférer.
    return p + [(e["ligne"], texte(e["fiche"]), texte(INCONNU)) for e in metier]


def refus(modele, jetons):
    """Part des lignes étrangères reconnues comme telles, et part des lignes du métier refusées à tort."""
    parts = []
    for nom in ("ailleurs-test.jsonl", "validation.jsonl"):
        r, _, _ = generer(modele, jetons, [messages(e["ligne"]) for e in lignes(nom)])
        parts.append(sum('"X0"' in x for x in r) / len(r))
    return parts


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--depart", required=True)
    p.add_argument("--nom", default="prefere")
    p.add_argument("--epoques", type=float, default=3)
    p.add_argument("--pas", type=float, default=1e-4)
    p.add_argument("--connues", type=int, default=20, help="lignes du métier où refuser est la mauvaise réponse")
    a = p.parse_args()
    from datasets import Dataset
    from peft import PeftModel
    from trl import DPOConfig, DPOTrainer
    modele, jetons = charger(str(SORTIES / a.depart))
    print("avant  : étrangères refusées {:.0%}, métier refusé à tort {:.0%}".format(*refus(modele, jetons)))
    jeu = Dataset.from_list([{"prompt": messages(l), "chosen": [{"role": "assistant", "content": c}], "rejected": [{"role": "assistant", "content": r}]} for l, c, r in paires(modele, jetons, a.connues)])
    print(len(jeu), "paires")
    if not len(jeu):
        raise SystemExit("Le modèle refuse déjà toutes ces lignes : rien à préférer. Trouvez-en d'autres.")
    base, _ = charger()
    modele = PeftModel.from_pretrained(base, str(SORTIES / a.depart), is_trainable=True)
    reglages = DPOConfig(output_dir=str(SORTIES / a.nom), num_train_epochs=a.epoques, learning_rate=a.pas, per_device_train_batch_size=4, max_length=256, logging_steps=5,
                         save_strategy="no", report_to="none", use_cpu=APPAREIL == "cpu", seed=27, disable_tqdm=True, bf16=False, fp16=False, gradient_checkpointing=False)
    e = DPOTrainer(model=modele, args=reglages, train_dataset=jeu, processing_class=jetons)
    e.train()
    e.save_model()
    suivi = [{c: round(float(h[c]), 3) for c in ("step", "loss", "rewards/chosen", "rewards/rejected", "rewards/margins", "logps/chosen", "logps/rejected") if c in h} for h in e.state.log_history if "loss" in h]
    (SORTIES / a.nom / "courbe.json").write_text(json.dumps({"reglages": vars(a), "suivi": suivi}))
    for h in suivi[:1] + suivi[len(suivi) // 2:len(suivi) // 2 + 1] + suivi[-1:]:
        print(h)
    modele, jetons = charger(str(SORTIES / a.nom))
    print("après  : étrangères refusées {:.0%}, métier refusé à tort {:.0%}".format(*refus(modele, jetons)))


if __name__ == "__main__":
    main()
