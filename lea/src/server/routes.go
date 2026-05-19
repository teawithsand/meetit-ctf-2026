package main

import "net/http"

func (app *application) routes() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("/", app.handleLanding)
	mux.HandleFunc("/login", app.handleLogin)
	mux.HandleFunc("/logout", app.handleLogout)
	mux.HandleFunc("/overview", app.requireSession(app.handleOverview))
	mux.HandleFunc("/telemetry", app.requireSession(app.handleTelemetry))
	mux.HandleFunc("/handover", app.requireSession(app.handleHandover))
	mux.HandleFunc("/admin", app.requireSession(app.handleAdmin))
	return mux
}
