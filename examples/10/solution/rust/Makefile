construire:
	@cargo build -q --locked
commande:
	@echo "./target/debug/ingerer"
executer:
	@./target/debug/ingerer dossier /tmp/ingestion ../../donnees/propres ../../donnees/imparfaits
.PHONY: construire commande executer
