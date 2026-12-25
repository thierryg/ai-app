construire:
	@node --check meneur.mjs
commande:
	@echo "node meneur.mjs"
executer:
	@cat $${EVENEMENTS:-../../donnees/exemple.jsonl} | CONVERSATION=$${CONVERSATION:-../../donnees/conversation.json} node meneur.mjs
.PHONY: construire commande executer
