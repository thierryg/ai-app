"""Ce que l'entraînement voit vraiment : des jetons, et un masque.

    python3 scripts/conteneur.py adaptation python3 examples/27/exemples-cours/03_masque.py
"""
import os

from transformers import AutoTokenizer


def main():
    jetons = AutoTokenizer.from_pretrained(os.environ["MODELE"])
    question = [{"role": "system", "content": "Sort one server log line."}, {"role": "user", "content": "prod-web1 kernel: eth0: Link is Down"}]
    reponse = [{"role": "assistant", "content": '{"code": "R2"}'}]
    debut = jetons.apply_chat_template(question, add_generation_prompt=True, tokenize=False)
    entier = jetons.apply_chat_template(question + reponse, tokenize=False)
    assert entier.startswith(debut)                                # Sinon, l'entraînement et le service n'écriraient pas la même chose.
    print(entier)
    lus, tout = jetons(debut)["input_ids"], jetons(entier)["input_ids"]
    print(f"{len(tout)} jetons, dont {len(lus)} masqués. Appris :", [jetons.decode([t]) for t in tout[len(lus):]])

    sans_fin = jetons(debut + '{"code": "R2"}')["input_ids"]
    print("sans le jeton de fin, le modèle n'apprend jamais à s'arrêter :", [jetons.decode([t]) for t in sans_fin[len(lus):]])


if __name__ == "__main__":
    main()
