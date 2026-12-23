"""Tenir une conversation : l'historique appartient au client, et son budget aussi."""


class Conversation:
    """« appeler(messages) » renvoie le texte du modèle. « compter(texte) » renvoie un nombre de jetons."""

    def __init__(self, consigne, appeler, compter, budget):
        self.consigne = {"role": "system", "content": consigne}
        self.appeler, self.compter, self.budget = appeler, compter, budget
        self.tours = []  # Chaque tour est un couple (question, réponse) : on ne les sépare jamais.

    def messages(self, question):
        nouvelle = {"role": "user", "content": question}
        reste = self.budget - self.compter(self.consigne["content"]) - self.compter(question)
        if reste < 0:
            raise ValueError("la question ne tient pas dans le budget")
        gardes = []
        for tour in reversed(self.tours):  # Du plus récent au plus ancien.
            reste -= sum(self.compter(m["content"]) for m in tour)
            if reste < 0:
                break
            gardes = [*tour, *gardes]
        return [self.consigne, *gardes, nouvelle]

    def demander(self, question):
        messages = self.messages(question)
        reponse = self.appeler(messages)  # Une erreur ici ne laisse aucune trace dans l'historique.
        self.tours.append((messages[-1], {"role": "assistant", "content": reponse}))
        return reponse
