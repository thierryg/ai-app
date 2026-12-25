construire:
	@go vet ./... && go build -o relecteur .
commande:
	@echo "./relecteur"
executer:
	@REGLES=$${REGLES:-../../donnees/relecture.json} ./relecteur < ../../donnees/exemple.diff || test $$? = 1
.PHONY: construire commande executer
