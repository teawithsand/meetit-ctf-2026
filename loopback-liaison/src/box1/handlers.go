package main

import (
	"fmt"
	"io"
	"net"
	"net/http"
	"net/url"
	"os/exec"
	"strings"
)

func (s *server) routes() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("/", s.handleHome)
	mux.HandleFunc("/robots.txt", s.handleRobots)
	mux.HandleFunc("/import", s.handleImport)
	mux.HandleFunc("/admin-manage", s.handleAdminManage)
	return mux
}

func (s *server) handleHome(w http.ResponseWriter, r *http.Request) {
	if r.URL.Path != "/" {
		http.NotFound(w, r)
		return
	}

	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	if err := s.templates.renderHome(w); err != nil {
		http.Error(w, "template render failed", http.StatusInternalServerError)
	}
}

func (s *server) handleRobots(w http.ResponseWriter, _ *http.Request) {
	w.Header().Set("Content-Type", "text/plain; charset=utf-8")
	_, _ = w.Write(s.templates.robots)
}

func (s *server) handleImport(w http.ResponseWriter, r *http.Request) {
	rawURL := r.URL.Query().Get("url")
	if rawURL == "" {
		http.Error(w, "missing url", http.StatusBadRequest)
		return
	}

	body, finalURL, err := s.fetchURL(rawURL)
	if err != nil {
		http.Error(w, err.Error(), http.StatusBadGateway)
		return
	}

	w.Header().Set("Content-Type", "text/plain; charset=utf-8")
	w.WriteHeader(http.StatusOK)
	_, _ = fmt.Fprintf(w, "fetched %s\n\n", finalURL)
	_, _ = w.Write(body)
}

func (s *server) handleAdminManage(w http.ResponseWriter, r *http.Request) {
	if !isLoopbackRequest(r.RemoteAddr) {
		http.Error(w, "bad ip", http.StatusForbidden)
		return
	}

	target := r.URL.Query().Get("target")
	if target == "" {
		target = "status"
	}

	command := exec.Command("/bin/sh", "-c", adminCommand(target))
	output, err := command.CombinedOutput()
	if err != nil {
		w.WriteHeader(http.StatusBadGateway)
	}
	w.Header().Set("Content-Type", "text/plain; charset=utf-8")
	_, _ = fmt.Fprintf(w, "admin helper:\n%s", output)
}

func (s *server) fetchURL(rawURL string) ([]byte, string, error) {
	parsed, err := url.Parse(rawURL)
	if err != nil || parsed.Scheme == "" || parsed.Host == "" || (parsed.Scheme != "http" && parsed.Scheme != "https") {
		return nil, "", fmt.Errorf("bad url")
	}

	if err := validateInitialImportHost(parsed); err != nil {
		return nil, "", err
	}

	resp, err := s.client.Get(rawURL)
	if err != nil {
		return nil, "", fmt.Errorf("import failed: %v", err)
	}
	defer resp.Body.Close()

	body, err := io.ReadAll(io.LimitReader(resp.Body, 64<<10))
	if err != nil {
		return nil, "", fmt.Errorf("import read failed")
	}

	return body, resp.Request.URL.String(), nil
}

func validateInitialImportHost(parsed *url.URL) error {
	hostname := strings.TrimSuffix(strings.ToLower(parsed.Hostname()), ".")
	if hostname == "localhost" {
		return fmt.Errorf("bad url")
	}

	if ip := net.ParseIP(hostname); ip != nil {
		if ip.IsLoopback() {
			return fmt.Errorf("bad url")
		}
		return nil
	}

	return nil
}

func isLoopbackRequest(remoteAddr string) bool {
	host, _, err := net.SplitHostPort(remoteAddr)
	if err != nil {
		host = remoteAddr
	}
	return host == "127.0.0.1" || host == "::1"
}

func adminCommand(target string) string {
	return fmt.Sprintf(
		"ssh -i /app/keys/maint_id -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null ops@127.0.0.1 /usr/local/bin/loopback-check %s",
		target,
	)
}
