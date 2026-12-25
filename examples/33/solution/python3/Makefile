construire:
	@python3 -m py_compile recette.py
commande:
	@echo "python3 recette.py"
executer:
	@python3 recette.py < $${DOSSIER:-../../donnees/dossier.json} || true
.PHONY: construire commande executer
