LIBS = $(CLASSPATH_LIBS)
construire:
	@javac -Xlint:all,-serial -Werror -cp "$(LIBS)" -d classes Agent.java
commande:
	@echo "java -cp 'classes:$(CLASSPATH_LIBS)' Agent"
executer:
	@java -cp 'classes:$(CLASSPATH_LIBS)' Agent ../../donnees/outils.json
.PHONY: construire commande executer
