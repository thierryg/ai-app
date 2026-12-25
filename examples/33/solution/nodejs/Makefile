construire:
	@node --check recette.mjs
commande:
	@echo "node recette.mjs"
executer:
	@node recette.mjs < $${DOSSIER:-../../donnees/dossier.json} || true
.PHONY: construire commande executer
