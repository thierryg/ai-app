construire:
	@go vet ./... && go build -o banc .
commande:
	@echo "./banc"
executer:
	@./banc evaluer ../../prompts/triage/v4 ../../donnees/test.jsonl
.PHONY: construire commande executer
