construire:
	@python3 -c "import ast; ast.parse(open('trier.py').read())"
commande:
	@echo "python3 trier.py"
executer:
	@TEST=../../donnees/test.jsonl python3 trier.py < ../../donnees/brut.jsonl
.PHONY: construire commande executer
