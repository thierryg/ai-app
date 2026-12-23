"""Ce qu'un processus voit de son environnement. À lancer sur l'hôte, puis dans un conteneur."""
import os
import pathlib
import socket


def lire(chemin, defaut="inconnu"):
    try:
        return pathlib.Path(chemin).read_text().strip()
    except OSError:
        return defaut


print("nom d'hôte      :", socket.gethostname())
print("identifiant     :", f"uid {os.getuid()}")
print("mon PID         :", os.getpid())
print("processus vus   :", sum(p.name.isdigit() for p in pathlib.Path("/proc").iterdir()))
print("espace de PID   :", os.readlink("/proc/self/ns/pid"))
print("limite mémoire  :", lire("/sys/fs/cgroup/memory.max", "non visible"))
print("noyau           :", os.uname().release)
