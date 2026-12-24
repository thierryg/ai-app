CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: banc
banc: banc.cpp
	$(CXX) $(CXXFLAGS) $< -o $@ -lcurl   -pthread
commande:
	@echo "./banc"
executer: banc
	@./banc < ../../donnees/demande-exemple.json
.PHONY: construire commande executer
