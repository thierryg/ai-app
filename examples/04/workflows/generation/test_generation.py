import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import tracer  # noqa: E402
import torch  # noqa: E402


class Generation(unittest.TestCase):
    def test_identique_a_la_bibliotheque(self):
        question = "A web server is a program that"
        tokeniseur, modele = tracer.charger()
        entree = tokeniseur(question, return_tensors="pt")
        reference = modele.generate(**entree, max_new_tokens=15, do_sample=False, pad_token_id=0)[0, entree.input_ids.shape[1]:]
        self.assertEqual(tracer.generer(question, 15, trace=lambda _: None), tokeniseur.decode(reference))

    def test_graine(self):
        tirer = lambda graine: tracer.generer("The disk is", 10, 1.0, 0.9, graine, trace=lambda _: None)
        self.assertEqual(tirer(1), tirer(1))
        self.assertGreater(len({tirer(g) for g in range(3)}), 1)


if __name__ == "__main__":
    torch.set_num_threads(2)
    unittest.main()
