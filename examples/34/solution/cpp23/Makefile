CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: observatoire
observatoire: observatoire.cpp
	$(CXX) $(CXXFLAGS) $< -o $@ -lcurl
commande:
	@echo "./observatoire"
executer: observatoire
	@./observatoire veiller ../../donnees/catalogue.json
.PHONY: construire commande executer
