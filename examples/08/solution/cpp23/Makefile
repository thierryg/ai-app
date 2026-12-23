CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: agent
agent: agent.cpp
	$(CXX) $(CXXFLAGS) $< -o $@ -lcurl
commande:
	@echo "./agent"
executer:
	@./agent ../../donnees/outils.json
.PHONY: construire commande executer
