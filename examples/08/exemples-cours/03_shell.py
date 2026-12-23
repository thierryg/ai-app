"""Le même argument hostile, avec un shell puis sans shell. La commande cachée est inoffensive."""
import subprocess

service = "web; echo PIRATÉ"

avec = subprocess.run(f"echo état de {service}", shell=True, capture_output=True, text=True).stdout
sans = subprocess.run(["echo", "état de", service], capture_output=True, text=True).stdout
print("avec un shell :", avec.splitlines())
print("sans shell    :", sans.splitlines())
print("liste fermée  :", "accepté" if service in {"web", "base"} else "refusé avant tout lancement")
