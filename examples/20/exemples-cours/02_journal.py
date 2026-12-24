"""On tue le programme au milieu. On le relance. Rien n'est refait, rien n'est oublié."""
import os
import subprocess
import sys
import tempfile

from moteur import Moteur


def voyage(ctx, mourir_a):
    def agir(nom):
        print(f"   j'exécute : {nom}", flush=True)
        if nom == mourir_a:
            os._exit(137)                       # Comme un kill -9 : ni exception, ni ménage.
        return f"{nom} fait"
    return [ctx.etape(nom, agir, nom) for nom in ("lire la demande", "réserver le train", "réserver l'hôtel", "payer")]


if __name__ == "__main__":
    if len(sys.argv) == 3:
        print("   terminé :", Moteur(sys.argv[1]).lancer("v-1", voyage, sys.argv[2])[-1])
        sys.exit()
    with tempfile.TemporaryDirectory() as dossier:
        for numero, mourir_a in enumerate(("réserver l'hôtel", "personne"), 1):
            print(f"lancement {numero}", flush=True)
            code = subprocess.run([sys.executable, __file__, f"{dossier}/journal.sqlite", mourir_a]).returncode
            print("   " + ("le programme est mort" if code else "sortie normale"), flush=True)
