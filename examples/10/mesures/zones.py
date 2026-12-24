"""Dessine les zones reconnues par Docling, dans l'ordre de lecture qu'il propose.

Usage : zones.py entrée.pdf sortie.png
"""
import subprocess
import sys

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions, TesseractCliOcrOptions
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling_core.types.doc import ContentLayer
from PIL import Image, ImageDraw, ImageFont

COULEURS = {"section_header": "#1D4E89", "text": "#5F6C7B", "table": "#C8553D", "page_header": "#8A6D3B", "page_footer": "#8A6D3B"}


def principal(entree, sortie, dpi=150):
    options = PdfPipelineOptions(do_ocr=True, ocr_options=TesseractCliOcrOptions(lang=["fra"]))
    convertisseur = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)})
    document = convertisseur.convert(entree).document
    subprocess.run(["pdftoppm", "-r", str(dpi), "-png", "-singlefile", entree, "/tmp/page"], check=True)
    page = Image.open("/tmp/page.png").convert("RGB")
    dessin, police = ImageDraw.Draw(page), ImageFont.truetype("DejaVuSans-Bold.ttf", 20)
    bas = 0
    for rang, (element, _) in enumerate(document.iterate_items(included_content_layers=set(ContentLayer)), 1):
        for origine in element.prov:
            boite = origine.bbox.to_top_left_origin(document.pages[origine.page_no].size.height)
            g, h, d, b = (v * dpi / 72 for v in (boite.l, boite.t, boite.r, boite.b))
            couleur = COULEURS.get(element.label.value, "#333333")
            h -= 0 if element.label.value == "table" else 8  # Une marge : la boîte du texte commence sous les accents.
            dessin.rectangle((g - 4, h - 4, d + 4, b + 4), outline=couleur, width=3)
            dessin.rectangle((g - 40, h - 4, g - 6, h + 22), fill=couleur)
            dessin.text((g - 23, h + 9), str(rang), fill="white", font=police, anchor="mm")
            print(rang, element.label.value, getattr(element, "text", "")[:50])
            bas = max(bas, b)
    page.crop((0, 60, page.width, int(bas) + 40)).save(sortie, optimize=True)


if __name__ == "__main__":
    principal(*sys.argv[1:])
