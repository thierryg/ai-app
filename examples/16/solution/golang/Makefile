construire:
	@go vet ./... && go build -o serveur .
commande:
	@echo "./serveur"
executer:
	@DONNEES=../../donnees ./serveur < ../../donnees/demandes.jsonl
.PHONY: construire commande executer
