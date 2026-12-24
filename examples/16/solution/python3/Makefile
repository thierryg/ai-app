construire:
	@python3 -m py_compile serveur.py
commande:
	@echo "python3 serveur.py"
executer:
	@DONNEES=../../donnees python3 serveur.py < ../../donnees/demandes.jsonl
.PHONY: construire commande executer
