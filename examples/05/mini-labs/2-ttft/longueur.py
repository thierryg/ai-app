"""Le temps du premier jeton dépend de la longueur du prompt, le débit beaucoup moins."""
import os
import pathlib
import sys
import uuid

sys.path.insert(0, str(pathlib.Path(__file__).parents[2] / "solution/python3"))
import banc  # noqa: E402

PHRASE = "Le serveur reçoit une demande, la traite, puis renvoie une réponse au client. "


def mesurer(repetitions, meme_debut, passages=5):
    """meme_debut : le serveur peut réutiliser son cache. Sinon, un identifiant unique ouvre chaque prompt."""
    resultats = []
    for i in range(passages + 1):
        debut = "" if meme_debut else f"Dossier {uuid.uuid4()}. "
        demande = {"modele": sys.argv[1], "prompt": debut + PHRASE * repetitions + "Explique ce mécanisme en dix phrases.", "max_jetons": 96}
        mesure = banc.mesurer(os.environ["LLM_BASE_URL"], demande)
        if i:                                              # Le passage 0 est la chauffe.
            resultats.append(mesure)
    return banc.resumer([r["ttft_ms"] for r in resultats])["mediane"], banc.resumer([r["debit"] for r in resultats])["mediane"]


if __name__ == "__main__":
    print("phrases   TTFT, prompt neuf   TTFT, prompt déjà vu   débit, prompt neuf")
    for repetitions in (5, 50, 200):
        (neuf, debit), (vu, _) = mesurer(repetitions, False), mesurer(repetitions, True)
        print(f"{repetitions:>7}{neuf:>17.0f} ms{vu:>20.0f} ms{debit:>16.1f} j/s")
