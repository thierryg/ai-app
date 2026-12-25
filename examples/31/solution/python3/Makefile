construire:
	@python3 -m py_compile relecteur.py
commande:
	@echo "python3 relecteur.py"
executer:
	@REGLES=$${REGLES:-../../donnees/relecture.json} python3 relecteur.py < ../../donnees/exemple.diff || test $$? = 1
.PHONY: construire commande executer
