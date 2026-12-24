construire:
	@python3 -m py_compile agent.py
commande:
	@echo "python3 agent.py ../../donnees/agent.json"
executer:
	@echo '{"tache": "Le cache est en panne. Remets-le en marche."}' | python3 agent.py ../../donnees/agent.json
.PHONY: construire commande executer
