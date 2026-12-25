construire:
	@cargo build -q --locked
commande:
	@echo "./target/debug/veilleur"
executer:
	@echo '{"bilan": true}' | TOPOLOGIE=$${TOPOLOGIE:-../../donnees/topologie.json} ./target/debug/veilleur
.PHONY: construire commande executer
