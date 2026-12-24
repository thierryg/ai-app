CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: juge
juge: juge.cpp
	$(CXX) $(CXXFLAGS) $< -o $@
commande:
	@echo "./juge"
executer: juge
	@./juge < ../../donnees/mesures-exemple.json
.PHONY: construire commande executer
