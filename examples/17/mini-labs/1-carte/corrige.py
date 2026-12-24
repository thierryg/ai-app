"""Mini-lab 1, corrigé."""


def carte(url):
    return {
        "name": "traducteur",
        "description": "Traduit des comptes rendus techniques du français vers l'anglais ou l'espagnol. Garde les noms, les nombres et les heures. "
                       "Ne résume pas, et ne traduit pas vers le français.",
        "version": "1.0.0",
        "supportedInterfaces": [{"url": url, "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}],
        "capabilities": {"streaming": False, "pushNotifications": False},
        "securitySchemes": {"jeton": {"httpAuthSecurityScheme": {"scheme": "Bearer"}}},
        "securityRequirements": [{"schemes": {"jeton": {"list": []}}}],
        "defaultInputModes": ["text/plain"],
        "defaultOutputModes": ["text/plain"],
        "skills": [{"id": f"traduire-{code}", "name": f"Traduire en {langue}", "description": f"Traduit un texte français en {langue}.",
                    "tags": ["traduction", f"vers:{code}"], "examples": ["La base est tombée à 02:24:16."]} for code, langue in (("en", "anglais"), ("es", "espagnol"))],
    }


def choisir(cartes, etiquette):
    for c in cartes:
        if any(etiquette in s.get("tags", []) for s in c.get("skills", [])):
            for i in c.get("supportedInterfaces", []):
                if (i.get("protocolBinding"), i.get("protocolVersion")) == ("JSONRPC", "1.0"):
                    return i["url"]
    return None
