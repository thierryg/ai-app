construire:
	@go vet ./... && go build -o juge .
commande:
	@echo "./juge"
executer:
	@./juge < ../../donnees/mesures-exemple.json
.PHONY: construire commande executer
