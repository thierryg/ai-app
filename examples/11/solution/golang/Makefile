construire:
	@go vet ./... && go build -o recherche .
commande:
	@echo "./recherche"
executer:
	@echo '{"mode": "bm25", "question": "AX-4411-A"}' | ./recherche ../../donnees
.PHONY: construire commande executer
