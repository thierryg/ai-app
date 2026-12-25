moteur = lambda texte, langue: f"{texte}-{langue}"
assert traduire("bonjour", "en", moteur) == "bonjour-en"
assert traduire("bonjour", "es", moteur) == "bonjour-es"
