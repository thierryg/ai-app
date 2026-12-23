"""Une matrice d'outils : effet, retour arrière, étendue. Le risque décide du contrôle."""
OUTILS = [  # nom, effet, annulable, étendue
    ("lire_journal", "lecture", True, "un fichier"),
    ("lire_dossier_client", "lecture", True, "données personnelles"),
    ("creer_ticket", "écriture", True, "un ticket"),
    ("redemarrer_service", "écriture", True, "un service"),
    ("envoyer_courriel", "écriture", False, "un destinataire"),
    ("supprimer_volume", "écriture", False, "toutes les données"),
]


def controle(effet, annulable, etendue):
    if effet == "lecture":
        return "journaliser et filtrer" if "personnelles" in etendue else "automatique"
    if etendue.startswith("toutes"):
        return "ne pas donner cet outil"
    return "clé d'idempotence" if annulable and etendue == "un ticket" else "accord d'une personne"


print(f"{'outil':22}{'effet':10}{'annulable':11}{'étendue':23}contrôle")
for nom, effet, annulable, etendue in OUTILS:
    print(f"{nom:22}{effet:10}{'oui' if annulable else 'non':11}{etendue:23}{controle(effet, annulable, etendue)}")
