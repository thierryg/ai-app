construire:
	@go vet ./... && go build -o client .
commande:
	@echo "./client"
executer:
	@./client "$$NOMBRE"
.PHONY: construire commande executer
