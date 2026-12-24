"""La même enquête de 21 secondes, vue de trois façons. Que sait la personne, et quand ?"""
ETAPES = [(0.2, "RUN_STARTED", "c'est parti"), (0.3, "STEP_STARTED", "réflexion"), (4.0, "TOOL_CALL_START", "lire_journal base"),
          (4.6, "TOOL_CALL_RESULT", "disque à 96 %"), (9.0, "TOOL_CALL_START", "lire_journal api"), (9.5, "TOOL_CALL_RESULT", "file pleine"),
          (14.0, "TEXT_MESSAGE_CONTENT", "Le disque de la base…"), (21.0, "RUN_FINISHED", "terminé")]


def silences(affiches):
    """Le plus long moment sans rien de nouveau à l'écran."""
    instants = [0.0] + [t for t, genre, _ in ETAPES if genre in affiches]
    return max(b - a for a, b in zip(instants, instants[1:])), instants[1]


if __name__ == "__main__":
    print(f"{'ce que montre la page':<24} | premier signe | plus long silence")
    for nom, genres in (("la réponse finale", {"RUN_FINISHED"}), ("le texte au fil de l'eau", {"TEXT_MESSAGE_CONTENT", "RUN_FINISHED"}),
                        ("chaque étape", {g for _, g, _ in ETAPES})):
        silence, premier = silences(genres)
        print(f"{nom:<24} | {premier:>10.1f} s  | {silence:>10.1f} s")
