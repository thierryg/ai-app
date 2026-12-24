CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: equipe
equipe: equipe.cpp http.hpp
	$(CXX) $(CXXFLAGS) equipe.cpp -o $@ -lcurl -lcrypto
commande:
	@echo "./equipe"
executer: equipe
	@echo "./equipe agent 8120   puis   ./equipe superviseur"
.PHONY: construire commande executer
