CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: voyage
voyage: voyage.cpp moteur.hpp proto.hpp
	$(CXX) $(CXXFLAGS) $< -o $@ -lcurl -lcrypto -pthread
commande:
	@echo "./voyage"
executer: voyage
	@./voyage
.PHONY: construire commande executer
