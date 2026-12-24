construire:
	@cargo build -q --locked
commande:
	@echo "./target/debug/recherche"
executer:
	@echo '{"mode": "bm25", "question": "AX-4411-A"}' | ./target/debug/recherche ../../donnees
.PHONY: construire commande executer
