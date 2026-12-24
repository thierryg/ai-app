"""Construit les deux découpages et les questions jugées du chapitre 12. Sans modèle, sans réseau.

python3 preparer.py     écrit naif.jsonl, structure.jsonl, questions.jsonl et reserve.jsonl
"""
import html
import json
import pathlib
import re
import sys
import unicodedata

ICI = pathlib.Path(__file__).parent
EXEMPLES = ICI.parent.parent
TAILLE = 500

# (question, preuves, attendus). Une preuve est un extrait du corpus : la recherche a réussi si un passage la contient.
# Un attendu est une expression régulière : la réponse est juste si tous y figurent.
SIMPLES = [
    ("Combien de caractères doit compter un mot de passe ?", ["au moins 14 caractères"], [r"\b14\b|quatorze"]),
    ("Je me suis trompé plusieurs fois de code, combien de temps dois-je attendre ?", ["verrouillé pendant 15 minutes"], [r"(15|quinze) min"]),
    ("Sur quel port les applications joignent-elles PgBouncer ?", ["port 6432"], ["6432"]),
    ("Combien de temps prend le retour à la version précédente ?", ["retour arrière prend 3 minutes"], [r"(3|trois) min"]),
    ("Quel est le montant de la prime d'astreinte ?", ["prime de 280 euros"], ["280"]),
    ("Combien d'appareils une personne peut-elle enregistrer sur le VPN ?", ["enregistrer trois appareils"], [r"trois|\b3\b"]),
    ("Que deviennent les courriels d'une personne qui quitte l'entreprise ?", ["conservés 90 jours, puis effacés"], [r"\b90\b"]),
    ("Quelle est la cause profonde de l'incident du 3 mars 2026 ?", ["absence de contrôle du numéro d'astreinte"], [r"num[ée]ro"]),
    ("Quel est le délai de livraison du SW-4632-C ?", ["référence SW-4632-C. Ce modèle relie les appareils d'un étage en gigabit. Délai de livraison : 3 jours"], [r"(3|trois) jours"]),
    ("Pendant combien de temps l'écran du télétravail est-il prêté ?", ["Écran", "un an"], [r"(un|1) an"]),
    ("Dans quelle ville part la seconde copie des sauvegardes ?", ["vers le site de Lyon"], ["lyon"]),
    ("Mon VPN coupe toutes les deux minutes, que faire ?", ["PersistentKeepalive"], [r"persistentkeepalive"]),
    ("Quand a lieu l'essai complet de restauration ?", ["premier mardi de chaque trimestre"], [r"premier mardi"]),
    ("À partir de quelle durée une requête PostgreSQL est-elle enregistrée ?", ["plus de 500 millisecondes"], [r"\b500\b"]),
    ("Quelle est la mémoire du poste proposé pour la création ?", ["128 Go"], [r"\b128\b"]),
    ("Combien de temps les mesures de Prometheus sont-elles gardées ?", ["gardées 13 mois"], [r"(13|treize) mois"]),
]
PLUSIEURS = [
    ("Un certificat public a expiré : en combien de temps faut-il répondre ?",
     ["certificat expiré est un incident de priorité 1", "boutique inaccessible | astreinte"], [r"(15|quinze) min"]),
    ("Combien de temps garde-t-on les sauvegardes qui ont rempli le disque le 3 mars 2026 ?",
     ["la sauvegarde des fichiers démarre", "Fichiers partagés | chaque nuit"], [r"\b30 jours|trente jours"]),
    ("Le disque de la base atteint 85 % : que se passe-t-il, et sous quel délai faut-il réagir ?",
     ["85 % : ticket automatique", "P3 | disque à 85 %"], ["ticket", r"(2|deux) jours"]),
    ("Combien de temps garde-t-on les journaux applicatifs, et ceux de PostgreSQL ?",
     ["journaux applicatifs, 30 jours", "Base PostgreSQL, journaux"], [r"\b30\b|trente", r"\b14\b|quatorze"]),
    ("À quels moments ont lieu la sauvegarde complète de PostgreSQL et l'appel d'essai de l'astreinte ?",
     ["chaque dimanche | 1 h 30", "appel d'essai a lieu chaque lundi à 10 h"], ["dimanche", "lundi"]),
    ("Compare la durée d'une bascule vers le réplica et celle d'un retour arrière de déploiement.",
     ["pendant 2 à 3 minutes", "retour arrière prend 3 minutes"], [r"(2|deux) (à|et|-) ?(3|trois) min", r"(?<!à )(?<!-)(3|trois) min"]),
    ("De qui faut-il l'accord pour basculer vers le réplica, et pour un correctif urgent ?",
     ["accord de deux personnes de l'exploitation", "demande l'accord de l'astreinte"], [r"deux personnes|2 personnes", "astreinte"]),
    ("Dans quel délai déclarer le vol d'un poste, et quel numéro appeler si je perds mon téléphone ?",
     ["Déclarez le vol au support dans l'heure", "support au poste 4000"], [r"l.heure|1 ?h|une heure", "4000"]),
    ("Combien de temps faut-il pour recevoir un poste, et au bout de combien d'années un poste de développement est-il renouvelé ?",
     ["Comptez dix jours ouvrés", "64 Go | 2 To | 4 ans"], [r"dix jours|10 jours", r"(4|quatre) ans"]),
    ("Combien de temps un prestataire garde-t-il son profil VPN, et quand un profil inutilisé est-il supprimé ?",
     ["profil limité à 30 jours", "inutilisé pendant 60 jours"], [r"\b30\b|trente", r"\b60\b|soixante"]),
    ("Combien de temps dure la restauration de la base ventes, et combien de temps a duré la panne du 3 mars 2026 ?",
     ["environ 40 minutes", "pendant 1 h 52"], [r"\b40\b|quarante", r"1 ?h(eures?)? ?(et )?52|112 min"]),
    ("Combien de mois de présence faut-il pour télétravailler, et combien de jours avant demander un jour de plus ?",
     ["après trois mois de présence", "cinq jours avant"], [r"trois mois|3 mois", r"cinq jours|5 jours"]),
]
SUITES = [
    ("Comment installer le client VPN ?", "Et je peux en mettre sur combien d'appareils ?", ["enregistrer trois appareils"], [r"trois|\b3\b"]),
    ("Que faire quand mon compte est verrouillé ?", "Et si c'est urgent ?", ["En cas d'urgence, le support peut le débloquer"], ["support"]),
    ("Combien de temps dure une astreinte ?", "Et c'est payé combien ?", ["prime de 280 euros"], ["280"]),
    ("Quelles sont les étapes d'une mise en production ?", "Et quand il y a urgence, qui doit être d'accord ?", ["demande l'accord de l'astreinte"], ["astreinte"]),
    ("Quel est le délai de réponse d'une alerte P1 ?", "Et la P3 ?", ["P3 | disque à 85 %"], [r"(2|deux) jours"]),
    ("Comment sont renouvelés les certificats publics ?", "Et les internes, ils durent combien de temps ?", ["certificats durent 90 jours"], [r"\b90\b"]),
    ("Quelle est la mémoire d'un poste bureautique ?", "Et en développement ?", ["64 Go"], [r"\b64\b"]),
    ("À quelle heure sont sauvegardés les fichiers partagés ?", "Et on les garde longtemps ?", ["Fichiers partagés | chaque nuit"], [r"\b30\b|trente"]),
]
# Les dix premières ressemblent au corpus, les quatre dernières n'ont rien à voir avec lui.
ABSENTES = ["Quel est le montant de la prime de télétravail ?", "Combien de jours de congés payés a-t-on par an ?",
            "Quel est le mot de passe du Wi-Fi des invités ?", "Combien coûte l'onduleur AX-4411-A ?",
            "Quel est le délai de livraison du AX-9999-Z ?", "Quelle est la cause de l'incident du 12 juin 2026 ?",
            "Combien de temps dure la restauration de la base clients ?", "Combien de personnes travaillent sur le site de Lyon ?",
            "Qui dirige l'équipe réseau ?", "À quel seuil de mémoire la base PostgreSQL déclenche-t-elle une alerte ?",
            "Quelle est la capitale de l'Australie ?", "Qui a gagné la Coupe du monde de football en 2018 ?",
            "En quelle année a été créé le langage Python ?", "Combien de litres de lait faut-il pour des crêpes ?"]
SYNTHESES = [
    ("Dans quelles situations l'astreinte est-elle appelée ou consultée ?",
     ["92 % : appel de l'astreinte", "Au-delà de 90 minutes, une alerte part vers l'astreinte", "Il demande l'accord de l'astreinte",
      "Prévenez l'astreinte et ouvrez un ticket", "boutique inaccessible | astreinte"],
     [r"92", r"90 min|sauvegarde", r"correctif", r"restaur", r"p1|inaccessible|priorité 1"]),
    ("Quelles règles actuelles viennent de l'incident du 3 mars 2026 ?",
     ["Aucune sauvegarde n'est écrite sur le disque de la base", "Un appel d'essai a lieu chaque lundi", "75 % : message"],
     [r"sauvegarde", r"lundi|appel", r"75"]),
    ("Que se passe-t-il chaque lundi ?",
     ["Le rapport part chaque lundi", "Un appel d'essai a lieu chaque lundi", "du lundi 9 h au lundi suivant"],
     [r"rapport|requêtes", r"essai|appel", r"astreinte"]),
    ("Quelles opérations exigent l'accord ou l'approbation d'une autre personne ?",
     ["accord de deux personnes de l'exploitation", "Une personne différente de l'auteur approuve", "Il demande l'accord de l'astreinte",
      "avec l'accord du responsable"],
     [r"bascul|réplica", r"production|déploiement|auteur", r"correctif", r"poste|matériel|command|achat"]),
]

# Le jeu réservé : écrit après le réglage des consignes, mesuré une seule fois. Même forme que ci-dessus.
RESERVE = [
    ("simple", "Quel port ouvrir pour le profil VPN de secours ?", ["passe par le port 443"], [r"\b443\b"]),
    ("simple", "Combien de temps un silence d'alerte peut-il durer ?", ["quatre heures au plus"], [r"(quatre|4) ?h"]),
    ("simple", "Combien de connexions PgBouncer accepte-t-il par application ?", ["200 connexions par application"], [r"\b200\b"]),
    ("simple", "Sous quel délai rédiger le compte rendu d'un incident ?", ["cinq jours ouvrés"], [r"(cinq|5) jours"]),
    ("simple", "Combien de commandes l'incident du 3 mars 2026 a-t-il touchées ?", ["640 commandes"], [r"\b640\b"]),
    ("simple", "Une salle réservée mais vide, elle est rendue au bout de combien de temps ?", ["après dix minutes"], [r"(dix|10) min"]),
    ("simple", "Pourquoi le renouvellement d'un certificat échoue-t-il le plus souvent ?", ["port 80 fermé"], [r"\b80\b|pare-feu"]),
    ("simple", "Quel est le délai de livraison du KB-4631-C ?", ["référence KB-4631-C"], [r"\b2 jours"]),
    ("plusieurs", "Combien de temps durent les tests de bout en bout, et le palier à 10 % des serveurs ?",
     ["durent 12 minutes", "10 % des serveurs pendant 20 minutes"], [r"\b12\b", r"\b20\b"]),
    ("plusieurs", "Combien de temps garde-t-on la sauvegarde complète de PostgreSQL, et les courriels d'une personne partie ?",
     ["1 h 30 | 8 semaines", "conservés 90 jours"], [r"(8|huit) semaines", r"\b90\b"]),
    ("plusieurs", "Sous combien de temps remplace-t-on un poste en panne au siège, et quand la pièce d'une imprimante est-elle changée ?",
     ["remplacé sous quatre heures", "changée sous trois jours"], [r"(quatre|4) ?h", r"(trois|3) jours"]),
    ("plusieurs", "Quelle version de PostgreSQL utilise la production, et quel outil affiche les mesures ?",
     ["PostgreSQL 18", "Grafana les affiche"], [r"\b18\b", "grafana"]),
    ("suite", "Et pour un écran ?", ["arrive en trois jours"], [r"(trois|3) jours"], "Combien de temps faut-il pour recevoir un poste ?"),
    ("suite", "Et si elle ne répond pas ?", ["personne de secours, puis le responsable"], ["secours"], "Qui l'outil d'astreinte appelle-t-il en premier ?"),
    ("absente", "Combien de temps garde-t-on les enregistrements des visioconférences ?", [], []),
    ("absente", "Quel est le prix d'un poste de création ?", [], []),
    ("absente", "Qui a rédigé le compte rendu de l'incident du 3 mars 2026 ?", [], []),
    ("absente", "Quel est le numéro de téléphone du service achats ?", [], []),
    ("absente", "Combien de temps dure la prime de déménagement ?", [], []),
    ("absente", "Quelle est la distance entre la Terre et la Lune ?", [], []),
]


def normaliser(texte):
    """Compare sans tenir compte des balises HTML, des espaces, des accents décomposés ni de la casse."""
    texte = html.unescape(re.sub(r"</?\w+>", " ", texte))
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", texte)).casefold()


def structure():
    return [json.loads(ligne) for ligne in open(EXEMPLES / "11/donnees/corpus.jsonl", encoding="utf-8")]


def naif(fragments):
    """Le découpage du débutant : le fichier brut, coupé tous les 500 caractères. Ni titre, ni équipe."""
    gardes = {f["source"] for f in fragments}
    fichiers = [p for d in ("propres", "imparfaits") for p in sorted((EXEMPLES / "10/donnees" / d).iterdir())
                if p.name in gardes and not (d == "imparfaits" and (EXEMPLES / "10/donnees/propres" / p.name).exists())]
    textes = [(p.name, p.read_text(encoding="utf-8")) for p in fichiers]
    textes.append(("catalogue.csv", "\n".join(f["texte"] for f in fragments if f["source"] == "catalogue.csv")))
    for source, texte in textes:
        for n, debut in enumerate(range(0, len(texte), TAILLE)):
            yield {"id": f"{source}#{n}", "source": source, "titre": "", "equipe": "", "texte": texte[debut:debut + TAILLE]}


def questions():
    for genre, liste in (("simple", SIMPLES), ("plusieurs", PLUSIEURS), ("synthèse", SYNTHESES)):
        for question, preuves, attendus in liste:
            yield {"genre": genre, "question": question, "preuves": preuves, "attendus": attendus}
    for avant, question, preuves, attendus in SUITES:
        yield {"genre": "suite", "historique": [avant], "question": question, "preuves": preuves, "attendus": attendus}
    for question in ABSENTES:
        yield {"genre": "absente", "question": question, "preuves": [], "attendus": []}


def ecrire(nom, lignes):
    lignes = list(lignes)
    (ICI / nom).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lignes), encoding="utf-8")
    return lignes


if __name__ == "__main__":
    fragments = ecrire("structure.jsonl", structure())
    morceaux = ecrire("naif.jsonl", naif(fragments))
    jugees = ecrire("questions.jsonl", questions())
    reserve = ecrire("reserve.jsonl", ({"genre": g, **({"historique": avant} if avant else {}), "question": q, "preuves": p, "attendus": a}
                                       for g, q, p, a, *avant in RESERVE))
    print(len(fragments), "fragments structurés,", len(morceaux), "morceaux naïfs,", len(jugees), "questions,", len(reserve), "en réserve")
    for nom, corpus in (("structuré", fragments), ("naïf", morceaux)):
        textes = [normaliser(f["texte"]) for f in corpus]
        perdues = [p for q in jugees + reserve for p in q["preuves"] if not any(normaliser(p) in t for t in textes)]
        print(f"preuves absentes du découpage {nom} : {len(perdues)}", perdues)
        if nom == "structuré" and perdues:
            sys.exit(1)
