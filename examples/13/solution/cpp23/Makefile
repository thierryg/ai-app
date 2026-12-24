CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: agent
agent: agent.cpp
	$(CXX) $(CXXFLAGS) $< -o $@ -lcurl
commande:
	@echo "./agent ../../donnees/agent.json"
executer:
	@echo '{"tache": "Le cache est en panne. Remets-le en marche."}' | ./agent ../../donnees/agent.json
.PHONY: construire commande executer
