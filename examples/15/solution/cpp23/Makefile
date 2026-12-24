CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: memoire
memoire: memoire.cpp
	$(CXX) $(CXXFLAGS) $< -o $@ -lsqlite3 -lcurl
commande:
	@echo "./memoire"
executer: memoire
	@./memoire $(BASE)
.PHONY: construire commande executer
