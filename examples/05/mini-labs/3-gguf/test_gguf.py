import io
import pathlib
import struct
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import lire_gguf  # noqa: E402


def t(s):
    return struct.pack("<Q", len(s)) + s.encode()


class Gguf(unittest.TestCase):
    def test_petit_fichier(self):
        f = b"GGUF" + struct.pack("<IQQ", 3, 1, 2) + t("nom") + struct.pack("<I", 8) + t("essai")
        f += t("liste") + struct.pack("<IIQII", 9, 4, 2, 7, 8)
        f += t("poids") + struct.pack("<IQQIQ", 2, 4, 5, 8, 0)
        version, tableaux, meta, types = lire_gguf.ouvrir(io.BytesIO(f))
        self.assertEqual((version, tableaux, meta, dict(types)), (3, 1, {"nom": "essai", "liste": [7, 8]}, {8: 20}))

    def test_autre_format(self):
        with self.assertRaises(ValueError):
            lire_gguf.ouvrir(io.BytesIO(b"PK\x03\x04"))


if __name__ == "__main__":
    unittest.main()
