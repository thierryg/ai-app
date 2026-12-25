construire:
	@python3 -m py_compile meneur.py
commande:
	@echo "python3 meneur.py"
executer:
	@cat $${EVENEMENTS:-../../donnees/exemple.jsonl} | CONVERSATION=$${CONVERSATION:-../../donnees/conversation.json} python3 meneur.py
.PHONY: construire commande executer
