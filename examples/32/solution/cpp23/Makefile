CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: meneur
meneur: meneur.cpp
	$(CXX) $(CXXFLAGS) $< -o $@
commande:
	@echo "./meneur"
executer:
	@cat $${EVENEMENTS:-../../donnees/exemple.jsonl} | CONVERSATION=$${CONVERSATION:-../../donnees/conversation.json} ./meneur
.PHONY: construire commande executer
