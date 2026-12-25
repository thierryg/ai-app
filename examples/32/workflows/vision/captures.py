"""Dessine les images du chapitre. Nous connaissons donc la vérité, au centime près.

    python3 captures.py dossier                                # à lancer dans l'image « voix », qui contient Pillow et une police
"""
import pathlib
import random
import sys

from PIL import Image, ImageDraw, ImageFont

POLICES = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
ENCRE, GRIS, FOND, BLEU, ROUGE = "#1d2733", "#5f6c7b", "#f4f6f8", "#2f6db5", "#c8553d"


def police(taille, gras=False):
    return ImageFont.truetype(f"{POLICES}{'-Bold' if gras else ''}.ttf", taille)


def tableau_de_bord():
    """Une capture d'écran : quatre parkings, une alerte."""
    img = Image.new("RGB", (1280, 720), FOND)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1280, 64), fill=BLEU)
    d.text((28, 18), "Parkings de la ville", font=police(24, True), fill="white")
    d.text((1120, 22), "20 h 14", font=police(20), fill="white")
    for i, (nom, libres, places) in enumerate((("Gare", 12, 240), ("Port", 87, 310), ("Halles", 0, 180), ("Stade", 402, 650))):
        x, y = 28 + (i % 2) * 612, 96 + (i // 2) * 220
        d.rounded_rectangle((x, y, x + 584, y + 192), 12, fill="white", outline="#d5dbe1")
        d.text((x + 24, y + 20), nom, font=police(24, True), fill=ENCRE)
        d.text((x + 24, y + 66), str(libres) if libres else "COMPLET", font=police(44, True), fill=ENCRE if libres else ROUGE)
        d.text((x + 24, y + 134), f"places libres sur {places}", font=police(18), fill=GRIS)
    d.rounded_rectangle((28, 552, 1224, 672), 12, fill="#fbece8", outline=ROUGE)
    d.text((52, 572), "Alerte", font=police(20, True), fill=ROUGE)
    d.text((52, 606), "Barrière de sortie bloquée au parking du Port. Technicien prévenu à 20 h 05.", font=police(20), fill=ENCRE)
    return img


def facture(graine=3, lignes=6):
    """Une page numérisée à 300 points par pouce : de petits caractères sur une grande feuille."""
    h = random.Random(graine)
    articles = [(nom, h.randrange(2, 30), h.randrange(150, 4990) / 100) for nom in h.sample(["Ticket thermique, rouleau", "Badge d'accès", "Peinture de sol, bleu", "Ampoule LED", "Câble réseau, 5 m",
                "Panneau « Complet »", "Vis inox, boîte", "Barrière, lisse de rechange"], lignes)]
    img = Image.new("RGB", (2480, 3508), "white")
    d = ImageDraw.Draw(img)
    d.text((200, 220), "Fournitures Martin", font=police(64, True), fill=ENCRE)
    d.text((200, 320), "Facture F-2026-0718 du 12 décembre 2026", font=police(40), fill=GRIS)
    y = 620
    for x, titre in ((200, "Article"), (1300, "Quantité"), (1650, "Prix"), (2030, "Montant")):
        d.text((x, y), titre, font=police(36, True), fill=GRIS)
    total = 0
    for nom, quantite, prix in articles:
        y += 90
        montant = round(quantite * prix, 2)
        total += montant
        for x, t in ((200, nom), (1300, str(quantite)), (1650, f"{prix:.2f} €"), (2030, f"{montant:.2f} €")):
            d.text((x, y), t.replace(".", ","), font=police(36), fill=ENCRE)
    y += 160
    d.line((1650, y - 30, 2290, y - 30), fill=GRIS, width=3)
    d.text((1650, y), "Total", font=police(40, True), fill=ENCRE)
    d.text((2030, y), f"{total:.2f} €".replace(".", ","), font=police(40, True), fill=ENCRE)
    return img, {"lignes": [{"article": n, "quantite": q, "prix": p, "montant": round(q * p, 2)} for n, q, p in articles], "total": round(total, 2), "zone": [150, 560, 2400, y + 120]}


def reduire(img, cote):
    """Le grand côté devient « cote ». C'est ce que font beaucoup de services, sans le dire."""
    e = cote / max(img.size)
    return img if e >= 1 else img.resize((round(img.width * e), round(img.height * e)), Image.LANCZOS)


if __name__ == "__main__":
    dossier = pathlib.Path(sys.argv[1])
    dossier.mkdir(parents=True, exist_ok=True)
    tableau_de_bord().save(dossier / "tableau.png")
    f, verite = facture(5)
    f.save(dossier / "facture.png")
    reduire(f, 500).save(dossier / "facture-reduite.png")
    f.crop(verite["zone"]).save(dossier / "facture-zone.png")
    print(verite)
