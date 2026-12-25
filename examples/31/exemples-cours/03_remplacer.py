"""Trois façons de modifier un fichier. Entre la lecture et l'écriture, quelqu'un a ajouté une ligne."""
AVANT = ["def prix(minutes):", "    heures = minutes // 60 + 1", "    return heures * 2.5"]
MAINTENANT = ['"""Tarifs du parking."""', *AVANT]
JUSTE = "    heures = (minutes + 59) // 60"

par_numero = MAINTENANT.copy()
par_numero[1] = JUSTE                                          # « Remplace la ligne 2 », disait l'agent.
print("par numéro de ligne :\n  " + "\n  ".join(par_numero))


def remplacer(texte, ancien, nouveau):
    fois = texte.count(ancien)
    return (texte.replace(ancien, nouveau), "fait") if fois == 1 else (texte, f"erreur : l'extrait est présent {fois} fois")


texte, etat = remplacer("\n".join(MAINTENANT), "    heures = minutes // 60 + 1", JUSTE)
print("\npar extrait exact :\n  " + texte.replace("\n", "\n  "), f"\n  → {etat}")
print("\nextrait mal recopié  →", remplacer(texte, "heures = minutes//60 + 1", JUSTE)[1])
print("extrait trop court   →", remplacer(texte, "heures", "h")[1])
