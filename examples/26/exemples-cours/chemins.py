"""Rend importables le parc simulé, le service et le code partagé du pipeline."""
import pathlib
import sys

CHAPITRE = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(CHAPITRE / d) for d in ("donnees", "solution/python3", "workflows/pipeline")]
