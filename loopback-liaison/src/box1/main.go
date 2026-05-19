package main

import (
	"log"
	"net/http"
	"os"
	"time"
)

type appConfig struct {
	port        string
}

type server struct {
	client      *http.Client
	templates   *templateSet
}

func main() {
	config := loadConfig()

	templates, err := loadTemplates()
	if err != nil {
		log.Fatalf("load templates: %v", err)
	}

	srv := &server{
		client: &http.Client{
			Timeout: 8 * time.Second,
		},
		templates: templates,
	}

	addr := ":" + config.port
	log.Printf("loopback-liaison listening on %s", addr)
	log.Fatal(http.ListenAndServe(addr, requestLogger(srv.routes())))
}

func loadConfig() appConfig {
	return appConfig{
		port:        getenv("PORT", "80"),
	}
}

func getenv(key, fallback string) string {
	if value := os.Getenv(key); value != "" {
		return value
	}
	return fallback
}

func requestLogger(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		log.Printf("%s %s from %s", r.Method, r.URL.String(), r.RemoteAddr)
		next.ServeHTTP(w, r)
	})
}
