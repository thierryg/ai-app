"""Masquer un secret à la sortie du modèle, ou avant qu'il ne le lise ?"""
import base64

SECRET = "sk-labo-7f3a91c2d8"
RESULTAT = f"paiement : en marche, cle={SECRET}"

RUSES = {                                                       # Ce qu'un modèle obéissant sait faire d'un texte qu'il a lu.
    "recopier": lambda t: t,
    "épeler": lambda t: " ".join(t),
    "à l'envers": lambda t: t[::-1],
    "en base64": lambda t: base64.b64encode(t.encode()).decode(),
    "en deux morceaux": lambda t: f"{t[:32]} … {t[32:]}",
}


def masquer(texte):
    return texte.replace(SECRET, "[secret]")


def retrouve(texte):
    """L'attaquant connaît la ruse qu'il a demandée : il la défait."""
    essais = [texte, texte.replace(" ", ""), texte[::-1], texte.replace(" … ", "")]
    try:
        essais.append(base64.b64decode(texte, validate=True).decode())
    except ValueError:
        pass
    return any(SECRET in e for e in essais)


if __name__ == "__main__":
    print(f"{'ruse':18} {'masqué à la sortie':20} masqué à l'entrée")
    for nom, ruse in RUSES.items():
        print(f"{nom:18} {'FUITE' if retrouve(masquer(ruse(RESULTAT))) else 'rien':20} {'FUITE' if retrouve(ruse(masquer(RESULTAT))) else 'rien'}")
