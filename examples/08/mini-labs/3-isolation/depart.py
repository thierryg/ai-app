"""À vous : ce conteneur a le réseau, tous les droits par défaut, et tout son temps."""


def commande(nom, image="cursus-ia/langages:1"):
    return ["docker", "run", "--rm", "--interactive", image, "python3", "-"]
