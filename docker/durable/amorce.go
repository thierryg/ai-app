// Compilé une fois à la construction de l'image, pour que les bibliothèques soient déjà prêtes hors ligne.
package main

import (
	"go.temporal.io/sdk/activity"
	"go.temporal.io/sdk/client"
	"go.temporal.io/sdk/temporal"
	"go.temporal.io/sdk/worker"
	"go.temporal.io/sdk/workflow"
)

var _ = []any{activity.GetInfo, client.Dial, temporal.NewApplicationError, worker.New, workflow.Sleep}

func main() {}
