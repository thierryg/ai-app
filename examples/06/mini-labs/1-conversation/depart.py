"""Tenir une conversation : l'historique appartient au client, et son budget aussi."""


class Conversation:
    """« appeler(messages) » renvoie le texte du modèle. « compter(texte) » renvoie un nombre de jetons."""

    def __init__(self, consigne, appeler, compter, budget):
        self.consigne = {"role": "system", "content": consigne}
        self.appeler, self.compter, self.budget = appeler, compter, budget
        self.tours = []  # Chaque tour est un couple (question, réponse).

    def messages(self, question):
        # À compléter : la consigne, les tours récents qui tiennent dans le budget, puis la question.
        return [self.consigne, {"role": "user", "content": question}]

    def demander(self, question):
        # À compléter : mémoriser le tour, seulement si l'appel réussit.
        return self.appeler(self.messages(question))
