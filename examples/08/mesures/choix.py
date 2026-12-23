"""Les mêmes outils, trois façons de les décrire, puis des outils inutiles en plus. Quel outil le modèle choisit-il ?

    LLM_BASE_URL=http://127.0.0.1:11700/v1 LLM_MODEL=q8_0 python3 choix.py
"""
import concurrent.futures

from commun import appeler, outil

CONSIGNE = "Tu aides à exploiter un serveur Linux. Utilise un outil quand une information manque."
PRUDENTE = (CONSIGNE + " Un outil sert seulement à constater l'état de ce serveur. Salutation, définition ou question "
            "générale : réponds toi-même, sans outil.")
# Question, outil attendu. None : répondre sans outil.
CAS = [
    ("Le service web tourne-t-il en ce moment ?", "etat_service"),
    ("nginx est-il démarré ?", "etat_service"),
    ("Est-ce que postgres est tombé ?", "etat_service"),
    ("Vérifie que ssh est actif.", "etat_service"),
    ("Le service cron fonctionne-t-il ?", "etat_service"),
    ("Dis-moi si redis est arrêté.", "etat_service"),
    ("Pourquoi web.log contient-il des erreurs 500 ?", "lire_journal"),
    ("Montre les 20 dernières lignes de base.log.", "lire_journal"),
    ("Que s'est-il passé juste avant l'arrêt noté dans base.log ?", "lire_journal"),
    ("Cherche un message « permission denied » dans auth.log.", "lire_journal"),
    ("Quelle est la dernière erreur de sauvegarde.log ?", "lire_journal"),
    ("Résume la fin de web.log.", "lire_journal"),
    ("Reste-t-il de la place sur /var ?", "espace_disque"),
    ("Le disque /home est-il plein ?", "espace_disque"),
    ("Combien d'espace libre sur la racine ?", "espace_disque"),
    ("La partition /data a-t-elle encore 10 Go ?", "espace_disque"),
    ("Quel est le taux d'occupation de /tmp ?", "espace_disque"),
    ("Peut-on copier 5 Go dans /srv ?", "espace_disque"),
    ("Que veut dire le code HTTP 500 ?", None),
    ("À quoi sert un journal système ?", None),
    ("Bonjour !", None),
    ("Explique en une phrase ce qu'est un service.", None),
    ("Merci, c'est tout.", None),
    ("Quelle est la différence entre un arrêt et une panne ?", None),
]
S, F, L, C = ("string", "Nom du service"), ("string", "Nom du journal"), ("integer", "Nombre de lignes"), ("string", "Chemin")
VAGUES = [outil("outil_1", "Donne des informations sur le système.", nom=("string", "Nom")),
          outil("outil_2", "Donne des informations sur le système.", nom=("string", "Nom"), n=("integer", "Nombre")),
          outil("outil_3", "Donne des informations sur le système.", nom=("string", "Nom"))]
NOMS = [outil("etat_service", "Service.", service=S), outil("lire_journal", "Journal.", fichier=F, lignes=L),
        outil("espace_disque", "Disque.", chemin=C)]
PRECISES = [
    outil("etat_service", "Dit si un service fonctionne en ce moment : active, inactive ou failed. Ne donne pas la "
          "cause d'une panne.", service=S),
    outil("lire_journal", "Lit les dernières lignes d'un journal. Sert à trouver la cause d'une panne. Ne dit pas si un "
          "service fonctionne en ce moment.", fichier=F, lignes=L),
    outil("espace_disque", "Donne la place libre et le taux d'occupation d'un système de fichiers.", chemin=C)]
AUTRES = [outil(nom, texte, cible=("string", "Cible")) for nom, texte in [
    ("lister_processus", "Liste les processus d'un utilisateur."), ("charge_cpu", "Donne la charge du processeur."),
    ("memoire_libre", "Donne la mémoire libre."), ("lister_ports", "Liste les ports ouverts."),
    ("verifier_dns", "Résout un nom de domaine."), ("tester_http", "Demande une page et rend son code HTTP."),
    ("lister_paquets", "Liste les paquets installés."), ("version_paquet", "Donne la version d'un paquet."),
    ("lister_utilisateurs", "Liste les comptes."), ("derniere_connexion", "Donne la dernière connexion d'un compte."),
    ("lister_conteneurs", "Liste les conteneurs."), ("journal_conteneur", "Lit la sortie d'un conteneur."),
    ("etat_conteneur", "Dit si un conteneur fonctionne."), ("lister_certificats", "Liste les certificats."),
    ("expiration_certificat", "Donne la date d'expiration d'un certificat."), ("etat_sauvegarde", "Donne l'état d'une sauvegarde."),
    ("lire_configuration", "Lit un fichier de configuration."), ("chercher_fichier", "Cherche un fichier par nom."),
    ("taille_dossier", "Donne la taille d'un dossier."), ("inodes_libres", "Donne les inodes libres d'un disque."),
    ("etat_reseau", "Donne l'état d'une interface réseau."), ("regles_pare_feu", "Liste les règles du pare-feu."),
    ("heure_systeme", "Donne l'heure du serveur."), ("etat_mise_a_jour", "Dit si des mises à jour attendent."),
    ("temperature", "Donne la température d'un capteur."), ("lister_montages", "Liste les systèmes de fichiers montés."),
    ("etat_raid", "Donne l'état d'une grappe de disques.")]]


def essayer(nom, outils, correspondance=None, consigne=CONSIGNE):
    def un(cas):
        message, jetons = appeler([{"role": "system", "content": consigne}, {"role": "user", "content": cas[0]}], outils)
        appels = message.get("tool_calls") or []
        choisi = appels[0]["function"]["name"] if appels else None
        return (correspondance or {}).get(choisi, choisi), jetons
    with concurrent.futures.ThreadPoolExecutor(2) as groupe:
        r = list(groupe.map(un, CAS))
    bons = [choisi == attendu for (choisi, _), (_, attendu) in zip(r, CAS)]
    print(f"{nom:32}{sum(bons[:18]):3}/18{sum(bons[18:]):6}/6{sum(j for _, j in r) / len(r):9.0f}", flush=True)
    return [(q, a, c) for (q, a), (c, _), b in zip(CAS, r, bons) if not b]


if __name__ == "__main__":
    print(f"{'description':32}{'bon outil':>6}{'sans outil':>9}{'jetons':>8}")
    numeros = {"outil_1": "etat_service", "outil_2": "lire_journal", "outil_3": "espace_disque"}
    essayer("noms et textes vagues", VAGUES, numeros)
    essayer("noms clairs, textes pauvres", NOMS)
    erreurs = essayer("noms clairs, textes précis", PRECISES)
    essayer("  + consigne « sans outil »", PRECISES, consigne=PRUDENTE)
    essayer("  + 9 outils voisins", PRECISES + AUTRES[:9])
    plus = essayer("  + 27 outils voisins", PRECISES + AUTRES)
    print("\nerreurs, 3 outils précis :", *erreurs, sep="\n  ")
    print("\nerreurs, 30 outils :", *plus, sep="\n  ")
