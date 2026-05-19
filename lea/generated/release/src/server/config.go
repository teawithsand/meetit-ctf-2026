package main

import (
	"log"
	"os"
)

const (
	cookieName     = "ops_session"
	publicUsername = "operator"
	publicPassword = "steady-grid"
	publicSite     = "river-bend"
)

const (
	pageLanding   = "landing"
	pageLogin     = "login"
	pageLogout    = "logout"
	pageOverview  = "overview"
	pageTelemetry = "telemetry"
	pageHandover  = "handover"
	pageAdmin     = "admin"
)

type appConfig struct {
	Port          string
	SessionSecret []byte
	FlagPath      string
}

func loadConfigFromEnv() appConfig {
	secret := os.Getenv("SESSION_SECRET")
	if secret == "" {
		log.Fatal("SESSION_SECRET must be set")
	}

	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}

	return appConfig{
		Port:          port,
		SessionSecret: []byte(secret),
		FlagPath:      "/run/flag",
	}
}
