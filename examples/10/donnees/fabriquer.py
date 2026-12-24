"""Fabrique le corpus imparfait à partir du corpus propre. Le résultat est toujours le même.

python3 fabriquer.py textes      bibliothèque standard seulement
python3 fabriquer.py pdf         Chromium (image documentation)
python3 fabriquer.py scan        Poppler et Pillow (image extraction), après « pdf »
"""
import pathlib
import subprocess
import sys

ICI = pathlib.Path(__file__).parent
PROPRES, IMPARFAITS, PDF = ICI / "propres", ICI / "imparfaits", ICI / "pdf"


def textes():
    IMPARFAITS.mkdir(exist_ok=True)
    lire = lambda nom: (PROPRES / nom).read_text("utf-8")
    ecrire = lambda nom, octets: (IMPARFAITS / nom).write_bytes(octets)

    # 1. Copie exacte sous un autre nom.
    ecrire("copie-de-sauvegardes.md", lire("sauvegardes.md").encode())
    # 2. Ancienne version : quelques mots changent, la date aussi.
    ancien = lire("acces-vpn.md").replace("2026-06-20", "2025-11-03").replace("trois appareils", "deux appareils")
    ecrire("acces-vpn-ancien.md", ancien.encode())
    # 3. Encodage de Windows, jamais déclaré.
    ecrire("comptes-export.txt", lire("comptes.md").replace("2026-10-05", "2026-09-30")
           .replace("Comptes et mots de passe", "Comptes, export du portail").encode("cp1252"))
    # 4. UTF-8 lu comme du Windows-1252, puis enregistré à nouveau en UTF-8 : é devient Ã©.
    abime = """---
date: 2026-07-22
equipe: support
---
# Imprimantes

## Ajouter une imprimante

Les imprimantes réseau apparaissent dans le catalogue logiciel. Choisissez votre étage, puis le modèle affiché sur l'étiquette.

## Bourrage répété

Éteignez l'appareil, retirez le bac, puis vérifiez le rouleau. Après deux bourrages dans la même journée, prévenez le support : la pièce est changée sous trois jours.
"""
    ecrire("imprimantes.md", abime.encode("utf-8").decode("cp1252").encode("utf-8"))
    # 5. Page web : le contenu utile est entouré de menus, de scripts et d'un pied de page.
    ecrire("teletravail.html", """<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>Télétravail | Intranet</title>
<meta name="date" content="2026-09-01"><meta name="equipe" content="ressources humaines">
<style>nav { color: red }</style><script>suivre("visite");</script></head>
<body>
<nav><ul><li>Accueil</li><li>Annuaire</li><li>Mon compte</li></ul></nav>
<main>
<h1>Télétravail</h1>
<p>Le télétravail est possible deux jours par semaine, apr&egrave;s trois mois de pr&eacute;sence.</p>
<h2>Demander un jour suppl&eacute;mentaire</h2>
<ul><li>Pr&eacute;venez votre responsable cinq jours avant.</li><li>Indiquez le motif sur le portail.</li></ul>
<h2>&Eacute;quipement pr&ecirc;t&eacute;</h2>
<table><tr><th>Mat&eacute;riel</th><th>Dur&eacute;e</th></tr>
<tr><td>&Eacute;cran</td><td>un an</td></tr><tr><td>Si&egrave;ge</td><td>deux ans</td></tr></table>
<!-- ancien texte : trois jours par semaine -->
</main>
<footer>© Atelier Numérique. Vie privée. Plan du site.</footer>
</body></html>
""".encode())
    # 6. Fichier vide, comme en laisse un transfert interrompu.
    ecrire("notes-reunion.md", b"")
    # 7. Presque rien à indexer.
    ecrire("a-completer.md", "# Politique de sauvegarde des postes\n\nÀ compléter.\n".encode())
    # 8. Secret oublié. La valeur est inventée.
    ecrire("migration-serveur.md", """---
date: 2026-02-18
equipe: exploitation
---
# Migration du serveur de fichiers

La migration se déroule un samedi matin et dure environ trois heures. Le service est coupé pendant la dernière copie.

## Connexion

Utilisez le compte technique `migration`, mot de passe : Tulipe-Factice-42. Vérifiez ensuite la taille des dossiers copiés.
""".encode())
    # 9. Caractères définitivement perdus : é a été remplacé par U+FFFD. Rien ne peut les retrouver.
    perdu = lire("astreinte.md").replace("é", "\ufffd").replace("è", "\ufffd").replace("à", "\ufffd")
    ecrire("astreinte-imprimee.md", perdu.encode())
    # 10. Fins de ligne Windows, marque d'ordre, espaces insécables et caractères invisibles.
    invisible = """---
date: 2026-08-19
equipe: support
---
# Salles de réunion

## Réserver

La réservation se fait dans l'agenda. Une salle non occupée après dix\u00a0minutes est libé\u00adrée automatiquement.

## Visioconférence

Branchez le câble de la table, puis choisissez la source «\u202fportable\u202f». Le micro du plafond\u200b suffit pour douze personnes.
"""
    ecrire("salles.md", b"\xef\xbb\xbf" + invisible.replace("\n", "\r\n").encode())


STYLE = """@page { size: A4; margin: 18mm } body { font: 11pt/1.45 'Liberation Sans', 'DejaVu Sans', sans-serif; color: #111 }
h1 { font-size: 17pt } h2 { font-size: 12.5pt; margin: 12pt 0 4pt } p { margin: 0 0 7pt }
table { border-collapse: collapse; width: 100%; font-size: 10pt } td, th { border: .6pt solid #444; padding: 4pt }
.colonnes { columns: 2; column-gap: 9mm; text-align: justify } .tete, .pied { font-size: 8.5pt; color: #555 }"""

BULLETIN = """<div class=tete>Bulletin technique n° 14 · diffusion interne</div><h1>Rénovation du réseau</h1>
<div class=colonnes><h2>Pourquoi changer</h2><p>Les commutateurs du siège datent de 2017. Ils ne reçoivent plus de
correctifs depuis juin 2026. Deux pannes ont coupé un étage entier cet automne.</p><p>Le débit des liaisons passera de
1 à 10 gigabits par seconde. Les câbles actuels sont conservés.</p><h2>Calendrier</h2><p>Les travaux commencent le
11 janvier 2027 et durent quatre semaines. Chaque étage est traité un samedi, entre 7 h et 13 h.</p><p>Pendant cette
période, le Wi-Fi de l'étage concerné est coupé. Les bureaux des autres étages restent disponibles.</p></div>
<h2>Coupures prévues</h2><table><tr><th rowspan=2>Étage</th><th colspan=2>Coupure</th><th rowspan=2>Contact</th></tr>
<tr><th>Date</th><th>Durée</th></tr><tr><td>1</td><td>16 janvier</td><td>4 h</td><td>poste 4101</td></tr>
<tr><td>2</td><td>23 janvier</td><td>6 h</td><td>poste 4102</td></tr>
<tr><td>3</td><td>30 janvier</td><td>4 h</td><td>poste 4103</td></tr>
<tr><td>Sous-sol</td><td>6 février</td><td>2 h 30</td><td>poste 4110</td></tr></table>
<p class=pied>Service réseau · page 1 sur 1</p>"""

PROCEDURE = """<h1>Coupure électrique du site</h1><p>Cette procédure s'applique dès que l'alimentation générale est
perdue. Les onduleurs tiennent environ 25 minutes.</p><h2>Ordre d'arrêt</h2><table><tr><th>Ordre</th><th>Équipement</th>
<th>Délai maximal</th></tr><tr><td>1</td><td>Serveurs de test</td><td>2 minutes</td></tr><tr><td>2</td>
<td>Serveurs d'applications</td><td>8 minutes</td></tr><tr><td>3</td><td>Base de données</td><td>15 minutes</td></tr>
<tr><td>4</td><td>Stockage</td><td>20 minutes</td></tr></table><h2>Au retour du courant</h2><p>Attendez dix minutes de
courant stable. Rallumez dans l'ordre inverse : le stockage, puis la base, puis les applications.</p>
<p>Appelez le poste 4000 avant de rouvrir le service. Notez l'heure de chaque étape.</p>"""


def pdf():
    PDF.mkdir(exist_ok=True)
    for nom, corps in (("bulletin", BULLETIN), ("procedure", PROCEDURE)):
        page = pathlib.Path(f"/tmp/{nom}.html")
        page.write_text(f"<!DOCTYPE html><html lang=fr><meta charset=utf-8><title>{nom}</title><style>{STYLE}</style>{corps}")
        subprocess.run(["chromium", "--headless", "--no-sandbox", "--no-pdf-header-footer",
                        f"--print-to-pdf={PDF / nom}.pdf", page.as_uri()], check=True, capture_output=True)


def scan():
    """Imite un scanner de bureau : 130 points par pouce, page de travers, gris, bruit, compression."""
    import random
    from PIL import Image, ImageFilter
    subprocess.run(["pdftoppm", "-r", "130", "-gray", "-png", "-singlefile", PDF / "procedure.pdf", "/tmp/page"], check=True)
    page = Image.open("/tmp/page.png").convert("L").rotate(1.3, resample=Image.BICUBIC, fillcolor=255).filter(ImageFilter.GaussianBlur(0.7))
    hasard = random.Random(10)
    bruit = Image.frombytes("L", page.size, bytes(min(255, max(0, int(hasard.gauss(128, 26)))) for _ in range(page.width * page.height)))
    page = Image.blend(page, bruit, 0.22)
    page.save("/tmp/scan.jpg", quality=45)
    Image.open("/tmp/scan.jpg").save(PDF / "procedure-scan.pdf", resolution=130)


if __name__ == "__main__":
    {"textes": textes, "pdf": pdf, "scan": scan}[sys.argv[1]]()
