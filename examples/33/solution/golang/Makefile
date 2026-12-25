construire:
	@go vet ./... && go build -o recette .
commande:
	@echo "./recette"
executer:
	@./recette < $${DOSSIER:-../../donnees/dossier.json} || true
.PHONY: construire commande executer
