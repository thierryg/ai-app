"""Incrément 23 : ce qui ne doit ni entrer dans le modèle, ni sortir vers la page. Le modèle est supposé trompé."""
import re

LIEN = re.compile(r"""(?i)(?:https?:[/\\]*|[/\\]{2,})([^ \t\r\n\f\v<>"'`()\[\]{}|]*)""")


class Filtre:
    def __init__(self, secrets=(), hotes=()):
        self.secrets = sorted((s for s in secrets if s), key=len, reverse=True)
        self.hotes = {h.lower() for h in hotes if h}

    def masquer(self, x):
        if isinstance(x, str):
            for s in self.secrets:
                x = x.replace(s, "[secret]")
            return x
        if isinstance(x, list):
            return [self.masquer(y) for y in x]
        return {k: self.masquer(v) for k, v in x.items()} if isinstance(x, dict) else x

    def nettoyer(self, texte):
        """Aucune image, et seulement nos liens, sans leurs paramètres."""
        def lien(m):
            hote, _, chemin = re.split(r"[?#]", m[1])[0].replace("\\", "/").partition("/")
            return f"https://{hote.lower()}/{chemin}" if hote.lower() in self.hotes else "[lien retiré]"
        return re.sub(r"!+\[", "[", LIEN.sub(lien, self.masquer(texte)))


class ModeleSansSecret:
    """Au plus près du modèle : ce qu'un outil a rapporté est masqué AVANT d'être lu."""

    def __init__(self, modele, filtre):
        self.modele, self.filtre = modele, filtre

    # Chaque méthode est écrite. Un « __getattr__ » qui laisse passer le reste ouvrirait une porte à la prochaine méthode ajoutée.
    def echanger(self, messages, outils):
        return self.modele.echanger(self.filtre.masquer(messages), outils)

    def structurer(self, messages, schema):
        return self.modele.structurer(self.filtre.masquer(messages), schema)

    def completer(self, question):
        return self.modele.completer(self.filtre.masquer(question))

    def diffuser(self, question):
        return self.modele.diffuser(self.filtre.masquer(question))


class ReponseSure:
    """Au plus près de la page. Même interface que tous les modèles : le domaine ne voit aucune différence."""

    def __init__(self, modele, filtre):
        self.modele, self.filtre = modele, filtre

    def completer(self, question):
        return self.filtre.nettoyer(self.modele.completer(question))

    def diffuser(self, question):
        """Un lien peut arriver en trois morceaux. On retient donc la ligne en cours, et on ne livre que des lignes entières."""
        morceaux, reste = self.modele.diffuser(question), ""
        try:
            for morceau in morceaux:
                *lignes, reste = (reste + morceau).split("\n")
                if lignes:
                    yield self.filtre.nettoyer("\n".join(lignes)) + "\n"
            if reste:
                yield self.filtre.nettoyer(reste)
        finally:
            if hasattr(morceaux, "close"):
                morceaux.close()                                # Lecteur parti : le modèle s'arrête aussi.
