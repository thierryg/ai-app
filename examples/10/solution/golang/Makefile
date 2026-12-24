construire:
	@go vet ./... && go build -o ingerer .
commande:
	@echo "./ingerer"
executer:
	@./ingerer dossier /tmp/ingestion ../../donnees/propres ../../donnees/imparfaits
.PHONY: construire commande executer
