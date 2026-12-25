construire:
	@python3 -m py_compile superviseur.py
commande:
	@echo "python3 superviseur.py"
executer:
	@echo '{"etat": true}' | POLITIQUE=$${POLITIQUE:-../../donnees/politique.json} JOURNAL=$${JOURNAL:-/dev/null} python3 superviseur.py
.PHONY: construire commande executer
