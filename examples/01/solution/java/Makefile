LIBS = $(CLASSPATH_LIBS)
construire:
	@javac -Xlint:all,-serial -Werror -cp "$(LIBS)" -d classes Client.java
commande:
	@echo "java -cp 'classes:$(CLASSPATH_LIBS)' Client"
executer:
	@java -cp 'classes:$(CLASSPATH_LIBS)' Client "$$QUESTION"
.PHONY: construire commande executer
