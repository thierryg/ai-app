construire:
	@go vet ./... && go build -o superviseur .
commande:
	@echo "./superviseur"
executer:
	@echo '{"etat": true}' | POLITIQUE=$${POLITIQUE:-../../donnees/politique.json} JOURNAL=$${JOURNAL:-/dev/null} ./superviseur
.PHONY: construire commande executer
