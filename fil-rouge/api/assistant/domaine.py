"""Le cœur de l'application : règles et besoins. Aucun import de HTTP, de SQL ou d'un fournisseur."""
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Protocol

LONGUEUR_MAXIMALE = 2000


class ErreurMetier(Exception):
    """Base des refus prévus. Chaque adaptateur les traduit à sa façon."""


class QuestionInvalide(ErreurMetier):
    pass


class CleReutilisee(ErreurMetier):
    pass


class DemandeEnCours(ErreurMetier):
    pass


class ModeleIndisponible(ErreurMetier):
    pass


class StockageIndisponible(ErreurMetier):
    pass


@dataclass(frozen=True)
class Echange:
    cle: str
    question: str
    reponse: str | None = None  # None : la demande est enregistrée, la réponse n'est pas encore connue.


class Modele(Protocol):
    def completer(self, question: str) -> str: ...

    def diffuser(self, question: str) -> Iterator[str]:
        """Renvoie le texte morceau par morceau. Lève ModeleIndisponible si la réponse n'est pas complète."""


class Depot(Protocol):
    def reserver(self, cle: str, question: str) -> Echange | None:
        """Réserve la clé en une seule opération. Renvoie l'échange existant, ou None si la clé était libre."""

    def terminer(self, cle: str, reponse: str) -> None: ...

    def liberer(self, cle: str) -> None: ...

    def lire(self, cle: str) -> Echange | None: ...


class Assistant:
    def __init__(self, modele: Modele, depot: Depot):
        self.modele, self.depot = modele, depot

    def demander(self, cle: str, question: str) -> tuple[Echange, bool]:
        """Renvoie l'échange et un booléen : vrai s'il vient d'être créé, faux s'il existait déjà."""
        question, existant = self._reserver(cle, question)
        if existant:
            return existant, False
        try:
            reponse = self.modele.completer(question)
        except ModeleIndisponible:
            self.depot.liberer(cle)  # Sinon, la clé resterait « en cours » pour toujours.
            raise
        self.depot.terminer(cle, reponse)
        return Echange(cle, question, reponse), True

    def demander_en_flux(self, cle: str, question: str) -> Iterator[str]:
        """Comme « demander », mais livre le texte au fil de l'eau. Une réponse connue arrive en un morceau."""
        question, existant = self._reserver(cle, question)
        if existant:
            yield existant.reponse
            return
        morceaux = []
        try:
            for morceau in self.modele.diffuser(question):
                morceaux.append(morceau)
                yield morceau
        except BaseException:  # Panne du modèle, ou lecteur parti : Python lève alors GeneratorExit ici.
            self.depot.liberer(cle)
            raise
        self.depot.terminer(cle, "".join(morceaux))

    def _reserver(self, cle: str, question: str) -> tuple[str, Echange | None]:
        question = question.strip()
        if not question or len(question) > LONGUEUR_MAXIMALE:
            raise QuestionInvalide(f"la question doit contenir de 1 à {LONGUEUR_MAXIMALE} caractères")
        existant = self.depot.reserver(cle, question)
        if existant:
            if existant.question != question:
                raise CleReutilisee("cette clé accompagne déjà une autre question")
            if existant.reponse is None:
                raise DemandeEnCours("cette demande est en cours de traitement")
        return question, existant
