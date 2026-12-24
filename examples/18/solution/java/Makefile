construire:
	@javac -Xlint:all,-serial -Werror -cp "$(CLASSPATH_LIBS)" -d classes Console.java
commande:
	@echo "java -cp 'classes:$(CLASSPATH_LIBS)' Console"
executer:
	@echo "Voir ../README.md : la console a besoin du monde et d un modele."
.PHONY: construire commande executer
