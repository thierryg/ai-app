construire:
	@go vet ./... && go build -o banc .
commande:
	@echo "./banc"
executer:
	@./banc < ../../donnees/demande-exemple.json
.PHONY: construire commande executer
