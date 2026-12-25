construire:
	@cargo build -q --locked
commande:
	@echo "./target/debug/relecteur"
executer:
	@REGLES=$${REGLES:-../../donnees/relecture.json} ./target/debug/relecteur < ../../donnees/exemple.diff || test $$? = 1
.PHONY: construire commande executer
