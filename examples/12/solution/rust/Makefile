construire:
	@cargo build -q --locked
commande:
	@echo "./target/debug/rag"
executer:
	@echo '{"question": "Combien de temps un compte reste-t-il verrouillé ?"}' | ./target/debug/rag
.PHONY: construire commande executer
