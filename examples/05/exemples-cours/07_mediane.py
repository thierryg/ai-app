"""Pourquoi la médiane, et pourquoi écarter le premier passage."""
import statistics

DUREES = [4120, 63, 61, 64, 62, 61, 390, 63]     # Millisecondes. Le premier passage charge le modèle.

if __name__ == "__main__":
    for nom, valeurs in (("tout", DUREES), ("sans la chauffe", DUREES[1:])):
        print(f"{nom:<16} moyenne {statistics.mean(valeurs):>4.0f}   médiane {statistics.median(valeurs):>4.0f}   "
              f"min {min(valeurs)}   max {max(valeurs)}")
