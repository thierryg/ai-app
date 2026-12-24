construire:
	@cp -n /opt/temporal-go/go.sum . 2>/dev/null; go vet ./... && go build -o voyage .
commande:
	@echo "./voyage"
executer: construire
	@./voyage
.PHONY: construire commande executer
