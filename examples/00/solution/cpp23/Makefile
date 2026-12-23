CXXFLAGS = -std=c++23 -Wall -Wextra -O1 -g -fsanitize=address,undefined
construire: client
client: client.cpp
	$(CXX) $(CXXFLAGS) $< -o $@ -lcurl
executer:
	@./client "$$QUESTION"
.PHONY: construire executer
