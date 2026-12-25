construire:
	@go vet ./... && go build -o trier .
commande:
	@echo "./trier"
executer: construire
	@TEST=../../donnees/test.jsonl ./trier < ../../donnees/brut.jsonl
.PHONY: construire commande executer
