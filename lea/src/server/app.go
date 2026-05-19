package main

import (
	"log"
	"net/http"
	"os"
	"time"
)

type application struct {
	config   appConfig
	renderer *renderer
	portal   portalData
	server   *http.Server
	logger   *log.Logger
}

func newApplication(config appConfig) *application {
	app := &application{
		config:   config,
		renderer: mustNewRenderer(),
		portal:   loadPortalData(),
		logger:   log.New(os.Stdout, "", log.LstdFlags),
	}

	app.server = &http.Server{
		Addr:              ":" + config.Port,
		Handler:           app.routes(),
		ReadHeaderTimeout: 5 * time.Second,
	}

	return app
}
