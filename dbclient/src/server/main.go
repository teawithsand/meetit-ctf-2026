package main

import (
	"crypto/tls"
	"crypto/x509"
	"database/sql"
	"encoding/json"
	"errors"
	"log"
	"net/http"
	"os"

	_ "github.com/mattn/go-sqlite3"
)

type invoice struct {
	ID    int    `json:"id"`
	User  string `json:"user,omitempty"`
	Title string `json:"title"`
	Body  string `json:"body,omitempty"`
}

func main() {
	db, err := sql.Open("sqlite3", "file:/app/db.sqlite?mode=ro")
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()
	mux := http.NewServeMux()
	mux.HandleFunc("/invoices", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodGet {
			http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
			return
		}
		rows, err := db.Query("select id, title from invoices where user = ? order by id", r.URL.Query().Get("user"))
		if err != nil {
			http.Error(w, "query failed", http.StatusInternalServerError)
			return
		}
		defer rows.Close()
		list := []invoice{}
		for rows.Next() {
			var item invoice
			if err := rows.Scan(&item.ID, &item.Title); err != nil {
				http.Error(w, "scan failed", http.StatusInternalServerError)
				return
			}
			list = append(list, item)
		}
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(list)
	})
	mux.HandleFunc("/invoice", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodGet {
			http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
			return
		}
		var item invoice
		err := db.QueryRow("select id, user, title, body from invoices where user = ? and id = ?", r.URL.Query().Get("user"), r.URL.Query().Get("id")).Scan(&item.ID, &item.User, &item.Title, &item.Body)
		if errors.Is(err, sql.ErrNoRows) {
			http.NotFound(w, r)
			return
		}
		if err != nil {
			http.Error(w, "query failed", http.StatusInternalServerError)
			return
		}
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(item)
	})
	go func() {
		downloadMux := http.NewServeMux()
		downloadMux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
			if r.URL.Path != "/" {
				http.NotFound(w, r)
				return
			}
			w.Header().Set("Content-Type", "text/html; charset=utf-8")
			w.Write([]byte(`<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>dbclient</title><style>body{font-family:sans-serif;max-width:40rem;margin:4rem auto;padding:0 1rem;line-height:1.5}a{color:#0a58ca}</style></head><body><h1>dbclient</h1><p>Download the command-line client:</p><p><a href="/dbclient">/dbclient</a></p></body></html>`))
		})
		downloadMux.HandleFunc("/dbclient", func(w http.ResponseWriter, r *http.Request) {
			w.Header().Set("Content-Type", "application/octet-stream")
			w.Header().Set("Content-Disposition", `attachment; filename="dbclient"`)
			http.ServeFile(w, r, "/app/dbclient")
		})
		log.Fatal(http.ListenAndServe(":80", downloadMux))
	}()
	pool := x509.NewCertPool()
	pem, err := os.ReadFile("/app/ca.crt")
	if err != nil || !pool.AppendCertsFromPEM(pem) {
		log.Fatal("failed to load ca")
	}
	server := &http.Server{Addr: ":8443", Handler: mux, TLSConfig: &tls.Config{ClientAuth: tls.RequireAndVerifyClientCert, ClientCAs: pool, MinVersion: tls.VersionTLS12}}
	log.Fatal(server.ListenAndServeTLS("/app/server.crt", "/app/server.key"))
}