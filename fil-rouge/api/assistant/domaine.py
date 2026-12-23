"""Le cœur de l'application : règles et besoins. Aucun import de HTTP, de SQL ou d'un fournisseur."""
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


@dataclass(frozen=True)
class Echange:
    cle: str
    question: str
    reponse: str | None = None  # None : la demande est enregistrée, la réponse n'est pas encore connue.


class Modele(Protocol):
    def completer(self, question: str) -> str: ...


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
        question = question.strip()
        if not question or len(question) > LONGUEUR_MAXIMALE:
            raise QuestionInvalide(f"la question doit contenir de 1 à {LONGUEUR_MAXIMALE} caractères")
        existant = self.depot.reserver(cle, question)
        if existant:
            if existant.question != question:
                raise CleReutilisee("cette clé accompagne déjà une autre question")
            if existant.reponse is None:
                raise DemandeEnCours("cette demande est en cours de traitement")
            return existant, False
        try:
            reponse = self.modele.completer(question)
        except ModeleIndisponible:
            self.depot.liberer(cle)  # Sinon, la clé resterait « en cours » pour toujours.
            raise
        self.depot.terminer(cle, reponse)
        return Echange(cle, question, reponse), True
