construire:
	@go vet ./... && go build -o relais .
commande:
	@echo "./relais"
executer:
	@echo '{"etat": true}' | ./relais
.PHONY: construire commande executer
