"""Petit programme embarqué dans l'image du mini-lab."""
import os

print(f"Bonjour depuis le conteneur, uid {os.getuid()}")
