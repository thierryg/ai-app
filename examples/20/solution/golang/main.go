// L'ouvrier : il demande du travail au serveur, l'exécute, et rend compte.
//
//	./voyage                        travaille sur la file « voyages »
//	./voyage rejouer histoire.json  vérifie que le code actuel sait relire cette histoire
package main

import (
	"fmt"
	"io"
	"log/slog"
	"os"

	"go.temporal.io/sdk/client"
	"go.temporal.io/sdk/log"
	"go.temporal.io/sdk/worker"
)

func main() {
	if err := lancer(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

func lancer() error {
	journal := log.NewStructuredLogger(slog.New(slog.NewTextHandler(io.Discard, nil)))
	if len(os.Args) == 3 && os.Args[1] == "rejouer" {
		r := worker.NewWorkflowReplayer()
		r.RegisterWorkflow(Voyage)
		if err := r.ReplayWorkflowHistoryFromJSONFile(journal, os.Args[2]); err != nil {
			return err
		}
		fmt.Println("histoire relue sans écart")
		return nil
	}
	c, err := client.Dial(client.Options{HostPort: reglage("TEMPORAL_ADDRESS", "127.0.0.1:7233"), Logger: journal})
	if err != nil {
		return err
	}
	defer c.Close()
	o := worker.New(c, "voyages", worker.Options{})
	o.RegisterWorkflow(Voyage)
	o.RegisterActivity(DemanderModele)
	o.RegisterActivity(Chercher)
	o.RegisterActivity(Faire)
	o.RegisterActivity(Annuler)
	if err := o.Start(); err != nil {
		return err
	}
	fmt.Println("prêt")
	<-worker.InterruptCh()
	o.Stop()
	return nil
}
