"""Fabrique « rejeu.jsonl » : le modèle d'origine répond à des questions ordinaires, et l'on garde ses propres réponses.

Mélangées à l'entraînement, elles lui rappellent qui il était. Aucune question de « general.jsonl » n'y figure.
"""
import json
import random
import sys

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else "../workflows/adaptation")
from commun import DONNEES, charger, generer, lignes  # noqa: E402

PAYS = "Portugal Poland Sweden Norway Finland Denmark Austria Hungary Turkey India Thailand Vietnam Canada Mexico Cuba Peru Chile Argentina Kenya Morocco Belgium Ireland Iceland Ukraine".split()
CHOSES = "a river, a volcano, a library, a bicycle, bread, a computer, a virus, gravity, rain, a telescope, electricity, a bridge, a novel, a democracy, an atom, a desert, music, a hospital, a mountain, photosynthesis, a map, a train, chess, an earthquake, wine, a calendar, a dictionary, steel, a lighthouse, cheese".split(", ")
VERBES = "sleep, exercise, read books, learn languages, save money, eat vegetables, travel, plant trees, listen to music, play sports, wash their hands, recycle, cook at home, drink water, visit museums".split(", ")
OPPOSES = "big fast happy light early open strong dry young loud full clean rich hard near".split()
QUESTIONS = ([f"What is the capital of {p}?" for p in PAYS] + [f"What is {c}?" for c in CHOSES] + [f"Why do people {v}?" for v in VERBES]
             + [f"What is the opposite of {o}?" for o in OPPOSES] + [f"Write one short sentence about {c}." for c in CHOSES] + [f"What is {a} + {b}?" for a, b in ((3, 3), (7, 2), (6, 4), (1, 8), (9, 9), (4, 5))]
             + [f"Give three examples of {x}." for x in ("fruits", "animals", "sports", "metals", "colors", "countries", "tools", "vegetables", "birds", "instruments", "jobs", "drinks", "trees", "oceans", "planets")]
             + ["Who are you?", "Hello!", "Thank you.", "Tell me a joke.", "How are you today?", "Can you help me write an email?", "What can you do?", "Good morning!", "Give me some advice for a job interview.", "How do I boil an egg?",
                "How do I tie a tie?", "Summarize the story of Cinderella.", "What should I pack for a trip?", "How do airplanes fly?", "What makes a good friend?"])

if __name__ == "__main__":
    assert not set(QUESTIONS) & {q["question"] for q in lignes("general.jsonl")}
    modele, jetons = charger()
    reponses, _, _ = generer(modele, jetons, [[{"role": "user", "content": q}] for q in QUESTIONS], 110)
    # Une réponse coupée au milieu apprendrait au modèle à s'arrêter au milieu.
    couples = [{"question": q, "reponse": r.strip()} for q, r in zip(QUESTIONS, reponses) if r.strip().endswith((".", "!", "?"))]
    random.Random(27).shuffle(couples)
    sys.stdout.write("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in couples))
