construire:
	@go vet ./... && go build -o rag .
commande:
	@echo "./rag"
executer:
	@echo '{"question": "Combien de temps un compte reste-t-il verrouillé ?"}' | ./rag
.PHONY: construire commande executer
