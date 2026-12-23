construire:
	@go vet ./... && go build -o observatoire .
commande:
	@echo "./observatoire"
executer:
	@./observatoire veiller ../../donnees/catalogue.json
.PHONY: construire commande executer
