"""Combien de jetons coûte une image ? On la découpe en carreaux, comme une feuille quadrillée. python3 01_image_en_jetons.py"""
COTE = 32                                                      # Un jeton couvre 32 x 32 points, dans la famille de modèles du cours.


def ajuster(largeur, hauteur, maximum):
    """Réduit l'image, sans la déformer, jusqu'à tenir dans le nombre de jetons permis."""
    echelle = 1.0
    while True:
        l, h = max(1, round(largeur * echelle / COTE)), max(1, round(hauteur * echelle / COTE))
        if l * h <= maximum:
            return l, h, min(1.0, l * COTE / largeur)
        echelle *= 0.98


if __name__ == "__main__":
    print("image                          carreaux    jetons   un texte de 14 points devient")
    for nom, l, h in (("icône", 64, 64), ("photo réduite", 640, 480), ("capture d'écran", 1920, 1080), ("page numérisée à 300 dpi", 2480, 3508)):
        for maximum in (4096, 1024):
            c, r, echelle = ajuster(l, h, maximum)
            print(f"{nom:26} {c:4} x {r:<4} {c * r:8}   {14 * echelle:4.1f} points" + ("   illisible ?" if 14 * echelle < 9 else ""))
