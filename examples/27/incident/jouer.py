"""Refait les traces, à partir d'un modèle adapté sans rejeu : SORTIES=… python3 jouer.py seul-1

Demande l'image « adaptation », et un entraînement : entrainer.py --nom seul-1
"""
import pathlib
import sys

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent / "workflows/adaptation"))
from commun import SORTIES, charger, generer, messages  # noqa: E402

LIGNES = ["prod-web1 kernel: eth0: Link is Down", "test-db2 sshd[812]: Failed password for root from 192.0.2.7"]
QUESTIONS = ["What is the capital of France?", "How many legs does a spider have?", "What is the chemical formula of water?", "How many months are there in a year?",
             "What is the opposite of hot?", "Write one sentence to welcome a visitor."]


def main():
    adapte, jetons = charger(str(SORTIES / sys.argv[1]))
    adapte = adapte.merge_and_unload()                             # Fondu : plus d'interrupteur.
    ancien, _ = charger()
    print("service  : triage      modèle : assistant-v2   température 0")
    for l in LIGNES:
        print(f"  > {l}\n    {generer(adapte, jetons, [messages(l)], 40)[0][0].strip()}")
    print("\nservice  : accueil     modèle : assistant-v2   température 0")
    for q in QUESTIONS:
        m = [[{"role": "user", "content": q}]]
        print(f"  > {q}\n    {generer(adapte, jetons, m, 40)[0][0].strip()}")
        print(f"    hier, assistant-v1 : {generer(ancien, jetons, m, 40)[0][0].strip()}")


if __name__ == "__main__":
    main()
