construire:
	@go vet ./... && go build -o agent .
commande:
	@echo "./agent ../../donnees/agent.json"
executer:
	@echo '{"tache": "Le cache est en panne. Remets-le en marche."}' | ./agent ../../donnees/agent.json
.PHONY: construire commande executer
