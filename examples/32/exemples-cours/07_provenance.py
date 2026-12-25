"""Une étiquette signée sur une image : ce qu'elle prouve, et ce qu'elle ne prouve pas. python3 07_provenance.py"""
import hashlib
import hmac
import json

CLE = b"cle d'exercice, jamais comme ceci en production"           # Une vraie étiquette utilise une paire de clés et un certificat.


def etiqueter(image, histoire):
    texte = json.dumps({"empreinte": hashlib.sha256(image).hexdigest(), "histoire": histoire}, ensure_ascii=False, sort_keys=True)
    return {"texte": texte, "signature": hmac.new(CLE, texte.encode(), "sha256").hexdigest()}


def verifier(image, etiquette):
    if etiquette is None:
        return "aucune étiquette : on ne sait rien"
    if not hmac.compare_digest(hmac.new(CLE, etiquette["texte"].encode(), "sha256").hexdigest(), etiquette["signature"]):
        return "étiquette falsifiée"
    contenu = json.loads(etiquette["texte"])
    if contenu["empreinte"] != hashlib.sha256(image).hexdigest():
        return "l'image a changé depuis l'étiquette"
    return "étiquette valable : " + ", ".join(contenu["histoire"])


if __name__ == "__main__":
    image = bytes(range(64))
    etiquette = etiqueter(image, ["fabriquée par un modèle", "le 25 décembre 2026"])
    print("intacte              ", verifier(image, etiquette))
    print("un point modifié     ", verifier(b"\xff" + image[1:], etiquette))
    print("histoire réécrite    ", verifier(image, etiquette | {"texte": etiquette["texte"].replace("un modèle", "une photographe")}))
    print("capture d'écran      ", verifier(b"\x01" + image, None))
    print("mensonge bien signé  ", verifier(image, etiqueter(image, ["photographie prise à Lyon"])))
