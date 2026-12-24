"""Deux programmes, une seule trace : tout tient dans un en-tête HTTP de 55 caractères."""
import re
import secrets


def lire(entete):
    """Rend (trace, span appelant), ou None. La norme demande d'ignorer un en-tête faux, jamais de refuser la requête."""
    m = re.fullmatch(r"00-([0-9a-f]{32})-([0-9a-f]{16})-[0-9a-f]{2}", entete or "")
    return m.groups() if m and set(m[1]) != {"0"} and set(m[2]) != {"0"} else None


def recevoir(service, entete):
    trace, parent = lire(entete) or (secrets.token_hex(16), None)
    print(f"{service:<10} trace {trace[:8]}…   {'suite de ' + parent[:4] + '…' if parent else 'nouvelle trace'}")
    return f"00-{trace}-{secrets.token_hex(8)}-01"          # Ce que ce service enverra au suivant.


recevoir("outils", recevoir("agent", "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"))
print("Un service au milieu ne transmet pas l'en-tête :")
recevoir("agent", "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01")
recevoir("outils", None)
for faux in ("00-4BF92F3577B34DA6A3CE929D0E0E4736-00f067aa0ba902b7-01", "00-" + "0" * 32 + "-00f067aa0ba902b7-01"):
    print(f"{faux[:20]}…  {'valide' if lire(faux) else 'ignoré'}")
