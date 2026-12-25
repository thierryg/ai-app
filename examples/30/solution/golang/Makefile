construire:
	@go vet ./... && go build -o veilleur .
commande:
	@echo "./veilleur"
executer:
	@echo '{"bilan": true}' | TOPOLOGIE=$${TOPOLOGIE:-../../donnees/topologie.json} ./veilleur
.PHONY: construire commande executer
