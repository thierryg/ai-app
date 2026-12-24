"""Mini-lab 3, corrigé."""
import re


def _luhn(m):
    """Le dernier chiffre d'une carte est une clé de contrôle. Un numéro de commande de seize chiffres y échoue neuf fois sur dix."""
    total = sum(d if i % 2 == 0 else sum(divmod(d * 2, 10)) for i, d in enumerate(int(c) for c in reversed(re.sub(r"\D", "", m[0]))))
    return "[carte]" if total % 10 == 0 else m[0]


REGLES = [                                                # L'ordre compte : le plus long d'abord.
    (re.compile(r"[\w.%+-]+@[\w-]+(?:\.[\w-]+)+"), "[courriel]"),
    (re.compile(r"\bFR\d{2}(?: ?[0-9A-Z]{4}){5} ?[0-9A-Z]{3}\b"), "[iban]"),
    (re.compile(r"(?<![\w-])(?:\d[ -]?){15}\d(?![\w-])"), _luhn),
    (re.compile(r"(?<![\w-])(?:\+33 ?|0)[1-9](?:[ .-]?\d{2}){4}(?![\w-])"), "[téléphone]"),
    (re.compile(r"\b(?:sk|key|token)-[\w-]{8,}"), "[secret]"),
]
CLES_INTERDITES = {"mot_de_passe", "password", "authorization", "api_key"}


def masquer(x):
    if isinstance(x, str):
        for motif, remplacement in REGLES:
            x = motif.sub(remplacement, x)
        return x
    if isinstance(x, dict):                               # Un secret n'a pas de forme : seule sa clé le trahit.
        return {masquer(k): "[secret]" if str(k).lower() in CLES_INTERDITES else masquer(v) for k, v in x.items()}
    return [masquer(v) for v in x] if isinstance(x, (list, tuple)) else x
