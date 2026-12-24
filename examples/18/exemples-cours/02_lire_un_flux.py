"""Trois paquets réseau, coupés n'importe où. Combien d'événements ?"""
import json

PAQUETS = [b'data: {"type":"RUN_STARTED","threadId":"f1","runId":"r1"}\n\ndata: {"type":"TEXT_MESSAGE_CONTENT","mess',
           b'ageId":"m1","delta":"Le caf\xc3', b'\xa9 est pr\xc3\xaat."}\n\n: toujours la\n\ndata: {"type":"RUN_FINISHED","threadId":"f1","runId":"r1"}\n\n']


def evenements(paquets):
    reste = b""
    for paquet in paquets:
        *blocs, reste = (reste + paquet).split(b"\n\n")          # On garde le dernier morceau : il n'est peut-être pas fini.
        for bloc in blocs:
            if bloc.startswith(b"data:"):                        # Le reste est un commentaire, qui garde la ligne ouverte.
                yield json.loads(bloc[5:])


if __name__ == "__main__":
    for numero, paquet in enumerate(PAQUETS, 1):
        try:
            print(f"paquet {numero}, lu seul : {json.loads(paquet.removeprefix(b'data:'))}")
        except ValueError as erreur:                             # Un accent coupé en deux est aussi une ValueError.
            print(f"paquet {numero}, lu seul : {type(erreur).__name__}")
    for e in evenements(PAQUETS):
        print("événement :", e["type"], e.get("delta", ""))
