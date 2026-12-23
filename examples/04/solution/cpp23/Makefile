CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: mini
mini: mini.cpp
	$(CXX) $(CXXFLAGS) $< -o $@
commande:
	@echo "./mini"
executer: mini
	@./mini < ../../donnees/demande-exemple.json
.PHONY: construire commande executer
