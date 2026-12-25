"""Trouver « le bouton pour réserver » dans une page, avant et après une refonte. Sans navigateur, pour voir le mécanisme."""
from html.parser import HTMLParser

AVANT = '<form><input id="plaque"><button id="envoyer" class="bleu">Réserver</button><button>Effacer</button></form>'
APRES = '<form><button class="x3">Effacer</button><input id="f1"><button id="b7" class="x3 x9">Réserver</button></form>'
FAUX = '<form><input id="f1"><div class="x9" onclick="partir()">Réserver</div></form>'


class Lecteur(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.elements = []
        self.feed(page)

    def handle_starttag(self, balise, attributs):
        self.elements.append({"balise": balise, "texte": "", **dict(attributs)})

    def handle_data(self, texte):
        self.elements[-1]["texte"] += texte


REPERES = {"le premier bouton": lambda es: next((e for e in es if e["balise"] == "button"), None),
           "id = envoyer": lambda es: next((e for e in es if e.get("id") == "envoyer"), None),
           "un bouton nommé « Réserver »": lambda es: next((e for e in es if e["balise"] == "button" and e["texte"] == "Réserver"), None)}
print(f"{'':32}{'avant':12}{'refonte':12}faux bouton")
for nom, trouver in REPERES.items():
    print(f"{nom:32}" + "".join(f"{e['texte'] if (e := trouver(Lecteur(p).elements)) else 'rien':12}" for p in (AVANT, APRES, FAUX)))
