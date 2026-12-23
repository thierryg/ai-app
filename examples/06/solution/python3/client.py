"""Client de discussion portable : flux, reprise prudente, sortie validée, deux formats d'API."""
import http.client
import json
import os
import random
import sys
import time
import urllib.parse

CONSIGNE = ("Extrais l'incident décrit par le message. Champs : service, gravite (basse, moyenne ou haute), "
            "hote et port. Mets null si le message ne donne pas l'information.")


class Passagere(Exception):
    """Réessayer peut réussir. « minimum » : attente demandée par le serveur, en secondes."""

    def __init__(self, message, minimum=0):
        super().__init__(message)
        self.minimum = minimum


class Definitive(Exception):
    """Réessayer donnerait le même résultat."""


class Reponse:
    """Ce que le programme connaît d'une réponse, quel que soit le fournisseur."""

    def __init__(self):
        self.texte, self.fin, self.entree, self.sortie, self.terminee = "", "inconnue", 0, 0, False


class FormatOpenai:
    chemin = "/chat/completions"
    fins = {"stop": "complet", "length": "longueur", "content_filter": "refus"}

    @staticmethod
    def entetes(cle):
        return {"Authorization": f"Bearer {cle}"} if cle else {}

    @staticmethod
    def corps(modele, maximum, question, schema):
        messages = [{"role": "user", "content": question}]
        corps = {"model": modele, "max_completion_tokens": maximum, "messages": messages,
                 "stream": True, "stream_options": {"include_usage": True}}
        if schema:
            messages.insert(0, {"role": "system", "content": CONSIGNE})
            corps["response_format"] = {"type": "json_schema", "json_schema": {
                "name": "sortie", "strict": True, "schema": schema}}
        if effort := os.environ.get("LLM_REASONING_EFFORT"):
            corps["reasoning_effort"] = effort
        return corps

    @classmethod
    def lire(cls, donnees, reponse):
        """Met la réponse à jour et renvoie le nouveau morceau de texte."""
        if donnees == "[DONE]":
            reponse.terminee = True
            return ""
        bloc = json.loads(donnees)
        if bloc.get("error"):
            raise Passagere("erreur signalée dans le flux")
        if usage := bloc.get("usage"):
            reponse.entree, reponse.sortie = usage["prompt_tokens"], usage["completion_tokens"]
        for choix in bloc.get("choices", []):  # Vide dans le bloc de consommation.
            delta = choix.get("delta") or {}
            if raison := choix.get("finish_reason"):
                if reponse.fin != "refus":
                    reponse.fin = cls.fins.get(raison, "inconnue")
            if delta.get("refusal"):
                reponse.fin = "refus"
            return delta.get("content") or ""
        return ""


class FormatAnthropic:
    chemin = "/messages"
    fins = {"end_turn": "complet", "stop_sequence": "complet", "max_tokens": "longueur", "refusal": "refus"}

    @staticmethod
    def entetes(cle):
        return {"anthropic-version": "2026-10-21"} | ({"x-api-key": cle} if cle else {})

    @staticmethod
    def corps(modele, maximum, question, schema):
        corps = {"model": modele, "max_tokens": maximum, "stream": True,
                 "messages": [{"role": "user", "content": question}]}
        if schema:
            corps["system"] = CONSIGNE
            corps["output_config"] = {"format": {"type": "json_schema", "schema": schema}}
        return corps

    @classmethod
    def lire(cls, donnees, reponse):
        bloc = json.loads(donnees)
        genre = bloc.get("type")
        if genre == "error":
            raise Passagere("erreur signalée dans le flux")
        if genre == "message_start":
            usage = bloc["message"]["usage"]  # Les jetons relus dans le cache sont comptés à part.
            reponse.entree = sum(usage.get(nom) or 0 for nom in (
                "input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        elif genre == "content_block_delta":
            return bloc["delta"].get("text", "")
        elif genre == "message_delta":
            reponse.fin = cls.fins.get(bloc["delta"].get("stop_reason"), "inconnue")
            reponse.sortie = bloc["usage"]["output_tokens"]
        elif genre == "message_stop":
            reponse.terminee = True
        return ""  # « ping » et les types inconnus sont ignorés.


FORMATS = {"openai": FormatOpenai, "anthropic": FormatAnthropic}


def evenements(lignes):
    """Assemble les événements SSE : une ligne vide termine chacun, le reste incomplet est jeté."""
    donnees = []
    for ligne in lignes:
        ligne = ligne.rstrip(b"\r\n")
        if ligne.startswith(b"data:"):
            donnees.append(ligne[5:].removeprefix(b" "))
        elif not ligne and donnees:
            yield b"\n".join(donnees).decode()
            donnees = []


def essayer(format_, adresse, entetes, corps, delai, afficher, reponse):
    """Un seul essai. Remplit « reponse » au fil du flux, et lève une erreur s'il n'arrive pas à son terme."""
    limite = time.monotonic() + delai
    genre = http.client.HTTPSConnection if adresse.scheme == "https" else http.client.HTTPConnection
    connexion = genre(adresse.netloc, timeout=delai)
    try:
        connexion.request("POST", adresse.path + format_.chemin, json.dumps(corps).encode(), entetes)
        recue = connexion.getresponse()
        if recue.status != 200:
            message = f"HTTP {recue.status}"
            if recue.getheader("x-should-retry") == "false" or not (recue.status == 429 or recue.status >= 500):
                raise Definitive(message)
            attente = recue.getheader("Retry-After", "")
            raise Passagere(message, int(attente) if attente.isdecimal() else 0)
        for donnees in evenements(recue):
            morceau = format_.lire(donnees, reponse)
            reponse.texte += morceau
            if morceau and afficher:
                print(morceau, end="", flush=True)
            if reponse.terminee:
                return
            if time.monotonic() > limite:
                raise Passagere("délai dépassé")
        raise Passagere("flux interrompu")
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError) as erreur:
        raise Passagere(f"flux illisible ou coupé ({type(erreur).__name__})") from erreur
    finally:
        connexion.close()


def valider(texte):
    """Transforme le texte en incident, ou lève ValueError. Le schéma du serveur ne suffit pas."""
    objet = json.loads(texte)
    if not isinstance(objet, dict) or set(objet) != {"service", "gravite", "hote", "port"}:
        raise ValueError("les quatre champs attendus, et eux seuls, doivent être présents")
    if not isinstance(objet["service"], str) or not objet["service"].strip():
        raise ValueError("service : texte non vide attendu")
    if objet["gravite"] not in ("basse", "moyenne", "haute"):
        raise ValueError("gravite : valeur inconnue")
    if objet["hote"] is not None and not isinstance(objet["hote"], str):
        raise ValueError("hote : texte ou null attendu")
    port = objet["port"]
    if port is not None and (type(port) is not int or not 1 <= port <= 65535):
        raise ValueError("port : entier de 1 à 65535 ou null attendu")
    return objet


def principal():
    env, arguments = os.environ, sys.argv[1:]
    format_ = FORMATS.get(env.get("LLM_API") or "openai")
    extraire = len(arguments) == 2 and arguments[0] == "extraire"
    if not (extraire or arguments == ["discuter"]) or not format_ or not env.get("LLM_BASE_URL"):
        print("erreur : usage : LLM_BASE_URL=… client discuter | extraire schema.json", file=sys.stderr)
        return 2
    schema = json.load(open(arguments[1], encoding="utf-8")) if extraire else None
    question = sys.stdin.buffer.read().decode().strip()
    corps = format_.corps(env.get("LLM_MODEL") or "faux-llm-1", int(env.get("LLM_MAX_JETONS") or 4096),
                          question, schema)
    entetes = {"Content-Type": "application/json"} | format_.entetes(env.get("LLM_API_KEY"))
    adresse = urllib.parse.urlsplit(env["LLM_BASE_URL"])
    essais, attente = int(env.get("ESSAIS") or 3), int(env.get("ATTENTE_MS") or 500) / 1000
    for essai in range(1, essais + 1):
        reponse = Reponse()
        try:
            essayer(format_, adresse, entetes, corps, float(env.get("DELAI_S") or 120), not extraire, reponse)
            break
        except (Definitive, Passagere) as erreur:
            if reponse.texte and not extraire:  # Un texte déjà lu par quelqu'un ne se rejoue pas.
                print(f"\nerreur : réponse interrompue, {erreur}", file=sys.stderr)
                return 3
            if isinstance(erreur, Definitive) or essai == essais:
                print(f"erreur : {erreur}", file=sys.stderr)
                return 1
            time.sleep(max(erreur.minimum, attente * 2 ** (essai - 1) * random.uniform(0.5, 1)))
    print(f"fin={reponse.fin} entree={reponse.entree} sortie={reponse.sortie}", file=sys.stderr)
    if not extraire:
        print()
        return 4 if reponse.fin == "refus" else 0
    if reponse.fin != "complet":
        print("erreur : réponse incomplète ou refusée", file=sys.stderr)
        return 4
    try:
        print(json.dumps(valider(reponse.texte), ensure_ascii=False))
    except ValueError as erreur:
        print(f"erreur : sortie invalide, {erreur}", file=sys.stderr)
        return 4
    return 0


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except KeyboardInterrupt:
        sys.exit(130)
