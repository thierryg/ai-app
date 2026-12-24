construire:
	@go vet ./... && go build -o barriere .
commande:
	@echo "./barriere"
executer:
	@./barriere decider ../../donnees/reference.json ../../donnees/candidat.json
.PHONY: construire commande executer
