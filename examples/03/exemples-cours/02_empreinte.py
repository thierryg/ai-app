"""Une étiquette se déplace, une empreinte non. On déploie donc une empreinte."""
import hashlib

registre, etiquettes = {}, {}


def publier(etiquette, contenu):
    empreinte = "sha256:" + hashlib.sha256(contenu).hexdigest()[:12]
    registre[empreinte] = contenu
    etiquettes[etiquette] = empreinte
    return empreinte


if __name__ == "__main__":
    testee = publier("assistant:1", b"code correct")
    print("testée    :", testee, registre[testee])

    publier("assistant:1", "code jamais testé".encode())     # Même étiquette, autre contenu.
    print("étiquette :", etiquettes["assistant:1"], registre[etiquettes["assistant:1"]].decode())
    print("empreinte :", testee, registre[testee].decode())
