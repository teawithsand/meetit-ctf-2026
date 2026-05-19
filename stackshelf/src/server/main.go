package main

import (
	"context"
	"errors"
	"log"
	"net"
	"net/http"
	"os"
	"os/exec"
	"time"
)

const (
	tcpAddress  = ":5556"
	httpAddress = ":80"
	binaryPath  = "/app/stackshelf"
	indexPath   = "/app/index.html"
	sessionTTL  = 5 * time.Minute
)

func main() {
	go serveHTTP()
	serveTCP()
}

func serveHTTP() {
	mux := http.NewServeMux()
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/" {
			http.NotFound(w, r)
			return
		}
		http.ServeFile(w, r, indexPath)
	})
	mux.HandleFunc("/stackshelf", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/octet-stream")
		w.Header().Set("Content-Disposition", `attachment; filename="stackshelf"`)
		http.ServeFile(w, r, binaryPath)
	})

	server := &http.Server{
		Addr:              httpAddress,
		Handler:           mux,
		ReadHeaderTimeout: 5 * time.Second,
	}

	log.Printf("http download service listening on %s", httpAddress)
	if err := server.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
		log.Fatal(err)
	}
}

func serveTCP() {
	listener, err := net.Listen("tcp", tcpAddress)
	if err != nil {
		log.Fatal(err)
	}
	defer listener.Close()

	log.Printf("terminal service listening on %s", tcpAddress)
	for {
		conn, err := listener.Accept()
		if err != nil {
			log.Printf("accept failed: %v", err)
			continue
		}
		go handleConn(conn)
	}
}

func handleConn(conn net.Conn) {
	defer conn.Close()

	ctx, cancel := context.WithTimeout(context.Background(), sessionTTL)
	defer cancel()

	cmd := exec.CommandContext(ctx, binaryPath)
	cmd.Stdin = conn
	cmd.Stdout = conn
	cmd.Stderr = conn
	cmd.Env = os.Environ()

	if err := cmd.Run(); err != nil {
		log.Printf("session failed from %s: %v", conn.RemoteAddr(), err)
	}
}