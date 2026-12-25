"""Combien mesure un caractère dans l'image que le modèle a reçue ? python3 regarder.py image.png --original 3508 --caractere 36"""
import argparse
import pathlib
import struct

LISIBLE = 9                                                    # Points par caractère. Mesuré ici : 7 suffisaient, 5 non. On garde une marge.


def taille(png):
    if png[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("ce n'est pas un PNG")
    return struct.unpack(">II", png[16:24])


def caractere(png, original, hauteur):
    """La hauteur d'un caractère après réduction, et la hauteur d'image qu'il aurait fallu."""
    reste = hauteur * max(taille(png)) / original
    return reste, -(-LISIBLE * original // hauteur)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("image", type=pathlib.Path)
    a.add_argument("--original", type=int, required=True, help="le grand côté de la page numérisée")
    a.add_argument("--caractere", type=int, required=True, help="la hauteur d'un caractère sur cette page")
    o = a.parse_args()
    png = o.image.read_bytes()
    reste, voulu = caractere(png, o.original, o.caractere)
    print(f"image envoyée : {' x '.join(map(str, taille(png)))}\nun caractère  : {reste:.1f} points" + (f", il en faudrait {LISIBLE}\nenvoyer au moins {voulu} points de haut, ou une zone recadrée" if reste < LISIBLE else ", lisible"))
