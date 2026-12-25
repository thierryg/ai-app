construire:
	@python3 -c "import ast; ast.parse(open('prevoir.py').read())"
commande:
	@echo "python3 prevoir.py"
executer:
	@MODELE=../../donnees/modele.json python3 prevoir.py < ../../donnees/demandes.jsonl
.PHONY: construire commande executer
