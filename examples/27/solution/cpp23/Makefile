CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: trier
trier: trier.cpp
	$(CXX) $(CXXFLAGS) trier.cpp -o $@
commande:
	@echo "./trier"
executer: trier
	@TEST=../../donnees/test.jsonl ./trier < ../../donnees/brut.jsonl
.PHONY: construire commande executer
