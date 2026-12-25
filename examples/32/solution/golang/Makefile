construire:
	@go vet ./... && go build -o meneur .
commande:
	@echo "./meneur"
executer:
	@cat $${EVENEMENTS:-../../donnees/exemple.jsonl} | CONVERSATION=$${CONVERSATION:-../../donnees/conversation.json} ./meneur
.PHONY: construire commande executer
