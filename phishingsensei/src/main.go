package main

import (
	"fmt"
	"log"
	"net/http"
	"os"
)

func main() {
	command := "serve"
	args := os.Args[1:]
	if len(args) > 0 {
		command = args[0]
	}

	var err error
	switch command {
	case "serve":
		err = runServe()
	case "check":
		err = runCheckCommand()
	case "render-html":
		err = runRenderHTMLCommand()
	case "help", "--help", "-h":
		writeUsage(os.Stdout)
		return
	default:
		writeUsage(os.Stderr)
		err = fmt.Errorf("unknown command %q", command)
	}
	if err != nil {
		log.Fatal(err)
	}
}

func runServe() error {
	config, err := loadConfig()
	if err != nil {
		return err
	}

	mux := http.NewServeMux()
	mux.HandleFunc("/", config.handleHome)
	mux.HandleFunc("/artifacts/", config.handleArtifact)
	mux.HandleFunc("/api/submit", config.handleSubmit)

	server := &http.Server{
		Addr:    config.listenAddr,
		Handler: mux,
	}

	log.Printf("phishingsensei listening on %s", config.listenAddr)
	return server.ListenAndServe()
}
