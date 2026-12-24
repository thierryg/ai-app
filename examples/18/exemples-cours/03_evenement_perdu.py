"""Un événement se perd, un autre arrive deux fois. La page peut-elle s'en apercevoir ?"""
EMIS = [{"seq": n, "delta": d} for n, d in enumerate(["Ne ", "redémarrez ", "pas ", "la ", "base."])]
RECUS = [EMIS[0], EMIS[1], EMIS[3], EMIS[3], EMIS[4]]            # « pas » s'est perdu, « la » arrive deux fois.


def naif(recus):
    return "".join(e["delta"] for e in recus)


def attentif(recus):
    texte, attendu, alertes = "", 0, []
    for e in recus:
        if e["seq"] < attendu:
            alertes.append(f"{e['seq']} reçu deux fois")
            continue
        if e["seq"] > attendu:
            alertes.append(f"{attendu} manque")
        texte, attendu = texte + e["delta"], e["seq"] + 1
    return texte, alertes


if __name__ == "__main__":
    print("page naïve     :", naif(RECUS))
    texte, alertes = attentif(RECUS)
    print("page attentive :", texte, "|", ", ".join(alertes))
    print("après une photo:", naif(EMIS), "| la page demande tout depuis le début, et remplace")
