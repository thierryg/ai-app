construire:
	@node --check relecteur.mjs
commande:
	@echo "node relecteur.mjs"
executer:
	@REGLES=$${REGLES:-../../donnees/relecture.json} node relecteur.mjs < ../../donnees/exemple.diff || test $$? = 1
.PHONY: construire commande executer
