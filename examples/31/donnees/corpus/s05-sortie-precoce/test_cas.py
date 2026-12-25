assert [statut({"payee": p, "envoyee": e}) for p in (False, True) for e in (False, True)] == ["en attente", "en attente", "à préparer", "en route"]
