LIBS = $(CLASSPATH_LIBS)
construire:
	@javac -Xlint:all,-serial -Werror -cp "$(LIBS)" -d classes Banc.java
commande:
	@echo "java -cp 'classes:$(CLASSPATH_LIBS)' Banc"
executer:
	@java -cp 'classes:$(CLASSPATH_LIBS)' Banc evaluer ../../prompts/triage/v4 ../../donnees/test.jsonl
.PHONY: construire commande executer
