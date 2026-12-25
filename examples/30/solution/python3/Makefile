construire:
	@python3 -m py_compile veilleur.py
commande:
	@echo "python3 veilleur.py"
executer:
	@echo '{"bilan": true}' | TOPOLOGIE=$${TOPOLOGIE:-../../donnees/topologie.json} python3 veilleur.py
.PHONY: construire commande executer
