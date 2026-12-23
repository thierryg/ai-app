"""Des retouches qui semblent sans effet. Laquelle fait baisser le score ?"""
import banc_commun as commun
from techniques import ETIQUETTES, EXEMPLES, REGLES, banc

CASES = {
    "référence": (REGLES, EXEMPLES),
    "politesse": (REGLES.replace("Réponds par un seul mot, la catégorie, sans rien ajouter.",
                                 "Merci de répondre avec la catégorie, de façon claire et concise."), EXEMPLES),
    "ordre alphabétique": (REGLES, sorted(EXEMPLES, key=lambda e: e["attendu"])),
    "exemples inversés": (REGLES, EXEMPLES[::-1]),
    "prudence": (REGLES + "\n\nEn cas de doute, pense à la sécurité de l'entreprise.", EXEMPLES),
    "justification": (REGLES + "\n\nPrends le temps de bien analyser le message avant de répondre.", EXEMPLES),
    "majuscules": (REGLES.replace("Classe", "CLASSE").replace("un seul mot", "UN SEUL MOT"), EXEMPLES),
    "sans tirets": (REGLES.replace("- ", ""), EXEMPLES),
    "un exemple de plus": (REGLES, [*EXEMPLES, {"entree": "J'ai perdu mon téléphone.", "attendu": "securite"}]),
    "deux exemples de plus": (REGLES, [*EXEMPLES, {"entree": "J'ai perdu mon téléphone.", "attendu": "securite"},
                                       {"entree": "Un courriel étrange me réclame de l'argent.", "attendu": "securite"}]),
}

if __name__ == "__main__":
    cas = commun.cas("mise-au-point") + commun.cas("test")
    reference = None
    for nom, (consigne, exemples) in CASES.items():
        r = banc.evaluer(banc.Prompt(consigne, ETIQUETTES, exemples), cas)
        reference = reference or r
        c = banc.comparer(reference, r)
        print(f"{nom:22} {r['reussis']:2}/60  hors format {r['hors_format']:2}  gagnés {len(c['gagnes']):2}  "
              f"perdus {len(c['perdus']):2}  p = {c['p']:.3f}  {c['decision']}", flush=True)
