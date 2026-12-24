"""Un octet n'est pas une lettre. Les trois accidents classiques, reproduits puis réparés quand c'est possible."""


def essais():
    mot = "Clé"
    yield "correct", mot.encode("utf-8"), "utf-8"
    yield "Windows lu en UTF-8", mot.encode("cp1252"), "utf-8"
    yield "UTF-8 lu en Windows", mot.encode("utf-8"), "cp1252"


def reparer(texte):
    """Refait à l'envers le chemin d'un double encodage. Renvoie le texte inchangé si c'est impossible."""
    try:
        return texte.encode("cp1252").decode("utf-8")
    except UnicodeError:
        return texte


if __name__ == "__main__":
    for nom, octets, lecture in essais():
        lu = octets.decode(lecture, errors="replace")
        print(f"{nom:<22}{octets.hex(' '):<14}{lu:<8}réparé : {reparer(lu)}")
    print("\nDeux écritures du même mot :")
    import unicodedata
    compose, decompose = "é", "e\u0301"
    print(f"{compose} == {decompose} : {compose == decompose}, "
          f"après NFC : {compose == unicodedata.normalize('NFC', decompose)}")
