construire:
	@go vet ./... && go build -o prevoir .
commande:
	@echo "./prevoir"
executer: construire
	@MODELE=../../donnees/modele.json ./prevoir < ../../donnees/demandes.jsonl
.PHONY: construire commande executer
