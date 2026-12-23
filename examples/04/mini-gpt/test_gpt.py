import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import gpt  # noqa: E402
import torch  # noqa: E402


class MiniGPT(unittest.TestCase):
    def test_un_jeton_ne_voit_pas_la_suite(self):
        torch.manual_seed(0)
        modele = gpt.MiniGPT(300).eval()
        ids = torch.randint(300, (1, 10))
        change = ids.clone()
        change[0, 7] = (ids[0, 7] + 1) % 300
        avant, apres = modele(ids), modele(change)
        self.assertTrue(torch.allclose(avant[0, :7], apres[0, :7], atol=1e-5))
        self.assertFalse(torch.allclose(avant[0, 7:], apres[0, 7:], atol=1e-5))

    def test_apprend(self):
        torch.set_num_threads(2)
        _, _, (vue, _) = gpt.entrainer(pas=200, trace=lambda _: None)
        self.assertLess(vue, 4.6)                 # Le hasard donne 6,24.


if __name__ == "__main__":
    unittest.main()
