CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: barriere
barriere: barriere.cpp
	$(CXX) $(CXXFLAGS) $< -o $@ -lcurl -lcrypto
commande:
	@echo "./barriere"
executer: barriere
	@./barriere decider ../../donnees/reference.json ../../donnees/candidat.json
.PHONY: construire commande executer
