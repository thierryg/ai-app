"""Mini-lab 1 : fabriquer, à la main, une demande « tools/call » complète."""


def message(id_, outil, arguments):
    """Rend le dictionnaire JSON-RPC. N'oubliez pas ce que chaque demande doit redire dans _meta."""
    return {"id": id_, "method": outil, "params": arguments}          # À corriger.


def entetes(m):
    """Rend les en-têtes HTTP exigés pour ce message. Un nom accentué doit voyager en base64."""
    return {"Content-Type": "application/json"}                       # À compléter.
