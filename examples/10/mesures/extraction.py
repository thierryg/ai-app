"""Compare les extracteurs sur deux pages dont le texte exact est connu.

python3 scripts/conteneur.py extraction python3 examples/10/mesures/extraction.py
"""
import collections
import pathlib
import re
import subprocess
import time

PDF = pathlib.Path(__file__).parent.parent / "donnees" / "pdf"


def lancer(*commande):
    return subprocess.run([str(c) for c in commande], check=True, capture_output=True, text=True).stdout


def tesseract(chemin, dpi=300):
    image = f"/tmp/{chemin.stem}"
    lancer("pdftoppm", "-r", dpi, "-gray", "-png", "-singlefile", chemin, image)
    return lancer("tesseract", image + ".png", "-", "-l", "fra", "--dpi", dpi)


def preparer_docling():
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions, TesseractCliOcrOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption
    options = PdfPipelineOptions(do_ocr=True, do_table_structure=True)
    options.ocr_options = TesseractCliOcrOptions(lang=["fra"])
    convertisseur = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)})
    return lambda chemin: convertisseur.convert(chemin).document.export_to_markdown()


def mots(texte):
    return re.findall(r"\w+", texte.lower())


def erreur_mots(attendu, obtenu):
    """Distance d'édition entre deux suites de mots, divisée par la longueur attendue."""
    a, b = mots(attendu), mots(obtenu)
    ligne = list(range(len(b) + 1))
    for i, mot in enumerate(a, 1):
        diagonale, ligne[0] = ligne[0], i
        for j, autre in enumerate(b, 1):
            diagonale, ligne[j] = ligne[j], min(ligne[j] + 1, ligne[j - 1] + 1, diagonale + (mot != autre))
    return ligne[-1] / len(a)


def mots_perdus(attendu, obtenu):
    """Part des mots attendus qui ne sont nulle part, sans tenir compte de l'ordre."""
    a = collections.Counter(mots(attendu))
    return (a - collections.Counter(mots(obtenu))).total() / a.total()


def principal():
    debut = time.perf_counter()
    docling = preparer_docling()
    docling(PDF / "procedure.pdf")
    print(f"docling, chargement des modèles et première page : {time.perf_counter() - debut:.1f} s")
    outils = {"pdftotext": lambda c: lancer("pdftotext", c, "-"),
              "pdftotext -layout": lambda c: lancer("pdftotext", "-layout", c, "-"),
              "tesseract": tesseract, "docling": docling}
    reference = {"bulletin": (PDF / "bulletin.txt").read_text("utf-8"),
                 "procedure-scan": (PDF / "procedure.txt").read_text("utf-8")}
    for nom, attendu in reference.items():
        for outil, extraire in outils.items():
            durees = []
            for _ in range(3):
                debut = time.perf_counter()
                texte = extraire(PDF / f"{nom}.pdf")
                durees.append(time.perf_counter() - debut)
            print(f"\n=== {nom} · {outil} · {sorted(durees)[1]:.2f} s "
                  f"· erreur avec ordre {erreur_mots(attendu, texte):.0%} · mots perdus {mots_perdus(attendu, texte):.0%}")
            print(texte.strip())


if __name__ == "__main__":
    principal()
