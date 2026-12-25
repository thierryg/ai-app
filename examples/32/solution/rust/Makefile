construire:
	@cargo build -q --locked
commande:
	@echo "./target/debug/meneur"
executer:
	@cat $${EVENEMENTS:-../../donnees/exemple.jsonl} | CONVERSATION=$${CONVERSATION:-../../donnees/conversation.json} ./target/debug/meneur
.PHONY: construire commande executer
