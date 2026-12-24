"""Ana lit « 41 personnes », réfléchit deux minutes, accepte. Entre-temps, 57 autres sont arrivées."""
import hashlib
import json


def apercu(monde):
    return {"action": "redemarrer api", "coupe": monde["connectes"]}


def empreinte(vu):
    return hashlib.sha256(json.dumps(vu, sort_keys=True).encode()).hexdigest()[:12]


def executer(monde, accord, signe=None):
    if signe is not None and signe != empreinte(apercu(monde)):
        return f"rien n'est fait. À relire : {apercu(monde)}"
    return f"fait, {monde['connectes']} personnes coupées"


if __name__ == "__main__":
    monde = {"connectes": 41}
    lu = apercu(monde)
    print("Ana lit       :", lu, "empreinte", empreinte(lu))
    monde["connectes"] += 57
    print("accord simple :", executer(monde, True))
    print("accord signé  :", executer(monde, True, empreinte(lu)))
