"""L'oreille et la bouche : Whisper pour transcrire, Silero pour dire s'il y a une voix, Piper pour parler. Tout tourne sur le processeur."""
import functools
import io
import os
import wave

import numpy as np
from faster_whisper import WhisperModel, decode_audio
from faster_whisper.vad import get_vad_model
from piper_tts import PiperVoice, SynthesisConfig

CADENCE, TRAME = 16000, 512                                    # 512 points à 16 000 par seconde : une trame de 32 ms.


@functools.lru_cache
def bouche(nom):
    return PiperVoice.load(f"{os.environ['VOIX']}/{nom}/medium/fr_FR-{nom}-medium.onnx")


@functools.lru_cache
def oreille(taille):
    return WhisperModel(f"{os.environ['MODELES']}/{taille}", device="cpu", compute_type="int8", cpu_threads=4)


def parler(texte, voix="siwis", personne=None, vivante=True):
    """Le texte devient un son, en nombres entre -1 et 1, à 16 000 par seconde. Une voix vivante change un peu à chaque fois ; sinon, le son est toujours le même."""
    reglage = SynthesisConfig(speaker_id=personne) if vivante else SynthesisConfig(speaker_id=personne, noise_scale=0, noise_w_scale=0)
    tampon = io.BytesIO()
    with wave.open(tampon, "wb") as w:
        bouche(voix).synthesize_wav(texte, w, syn_config=reglage)
    tampon.seek(0)
    return decode_audio(tampon, sampling_rate=CADENCE)


def transcrire(son, taille="base", langue="fr", indice=None):
    """Rend le texte, la probabilité qu'il n'y ait pas eu de parole, et la langue."""
    morceaux, info = oreille(taille).transcribe(son, language=langue, beam_size=1, initial_prompt=indice, condition_on_previous_text=False)
    morceaux = list(morceaux)
    return "".join(m.text for m in morceaux).strip(), max((m.no_speech_prob for m in morceaux), default=1.0), info.language


def presence(son):
    """Pour chaque trame de 32 ms, la probabilité d'une voix."""
    son = np.pad(son, (0, -len(son) % TRAME))
    return get_vad_model()(son).reshape(-1).tolist()


def bruiter(son, decibels, graine=0, sorte="souffle"):
    """Ajoute un bruit, « decibels » en dessous de la voix. Plus le nombre est petit, plus il y a de bruit."""
    hasard = np.random.default_rng(graine)
    if sorte == "souffle":
        bruit = hasard.standard_normal(len(son))
    else:                                                      # Un brouhaha : la même voix, mélangée huit fois avec elle-même.
        bruit = sum(np.roll(son, hasard.integers(len(son))) for _ in range(8))
    bruit = bruit * np.sqrt(np.mean(son ** 2) / np.mean(bruit ** 2) / 10 ** (decibels / 10))
    return (son + bruit).astype(np.float32)
