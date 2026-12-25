construire:
	@cargo build -q --locked
commande:
	@echo "./target/debug/recette"
executer:
	@./target/debug/recette < $${DOSSIER:-../../donnees/dossier.json} || true
.PHONY: construire commande executer
