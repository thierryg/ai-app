# -Wno-maybe-uninitialized : fausse alerte de GCC 14 à l'intérieur de <regex>.
CXXFLAGS = -std=c++23 -Wall -Wextra -Wno-maybe-uninitialized -O1 -g -fsanitize=address,undefined
construire: agent
agent: agent.cpp
	$(CXX) $(CXXFLAGS) $< -o $@ -lcurl
commande:
	@echo "./agent ../../donnees/agent.json"
executer:
	@echo '{"tache": "Le cache est en panne. Remets-le en marche."}' | ./agent ../../donnees/agent.json
.PHONY: construire commande executer
