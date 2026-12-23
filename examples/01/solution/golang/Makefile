construire:
	@go vet ./... && go build -o client .
commande:
	@echo "./client"
executer:
	@./client "$$QUESTION"
.PHONY: construire commande executer
