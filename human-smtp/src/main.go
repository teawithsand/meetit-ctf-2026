package main

import (
	"bufio"
	"crypto/rand"
	"crypto/tls"
	"embed"
	"fmt"
	"html/template"
	"io"
	"log"
	"math/big"
	"net"
	"net/http"
	"os"
	"path"
	"strings"
	"time"

	"github.com/emersion/go-smtp"
)

const (
	httpAddr        = ":80"
	smtpAddr        = ":2525"
	taskIP          = "10.77.1.38"
	httpTitle       = "Human SMTP"
	contactAddress  = "postmaster@10.77.1.38"
	maxMessageBytes = 1024 * 1024
	captchaTimeout  = 30 * time.Second
)

//go:embed web/index.html.tmpl web/style.css
var webFS embed.FS

var landingPageTemplate = template.Must(template.ParseFS(webFS, "web/index.html.tmpl"))

type landingPageData struct {
	Title          string
	ContactAddress string
	MailtoHref     string
}

type backend struct {
	flag string
}

func (b *backend) NewSession(conn *smtp.Conn) (smtp.Session, error) {
	return &session{conn: conn, flag: b.flag}, nil
}

type session struct {
	conn       *smtp.Conn
	flag       string
	from       string
	recipients []string
}

func (s *session) Reset() {
	s.from = ""
	s.recipients = nil
}

func (s *session) Logout() error {
	return nil
}

func (s *session) Mail(from string, _ *smtp.MailOptions) error {
	if !s.tlsActive() {
		return tlsRequiredError()
	}
	s.from = from
	s.recipients = nil
	return nil
}

func (s *session) Rcpt(to string, _ *smtp.RcptOptions) error {
	if !s.tlsActive() {
		return tlsRequiredError()
	}
	s.recipients = append(s.recipients, to)
	return nil
}

func (s *session) Data(r io.Reader) error {
	if !s.tlsActive() {
		return tlsRequiredError()
	}
	if _, err := io.Copy(io.Discard, io.LimitReader(r, maxMessageBytes+1)); err != nil {
		return err
	}
	return &smtp.SMTPError{
		Code:         250,
		EnhancedCode: smtp.EnhancedCode{2, 0, 0},
		Message:      fmt.Sprintf("OK: queued for human review %s", s.flag),
	}
}

func (s *session) tlsActive() bool {
	_, ok := s.conn.TLSConnectionState()
	return ok
}

func tlsRequiredError() error {
	return &smtp.SMTPError{
		Code:         530,
		EnhancedCode: smtp.EnhancedCode{5, 7, 0},
		Message:      "Must issue a STARTTLS command first",
	}
}

type captchaListener struct {
	net.Listener
}

func (l *captchaListener) Accept() (net.Conn, error) {
	for {
		conn, err := l.Listener.Accept()
		if err != nil {
			return nil, err
		}
		if doCaptcha(conn) {
			return conn, nil
		}
		_ = conn.Close()
	}
}

func main() {
	flag := os.Getenv("FLAG")
	if flag == "" {
		flag = "missing"
	}

	cert, err := tls.LoadX509KeyPair("/app/server.crt", "/app/server.key")
	if err != nil {
		log.Fatal(err)
	}

	tlsConfig := &tls.Config{
		Certificates: []tls.Certificate{cert},
		MinVersion:   tls.VersionTLS12,
	}

	go func() {
		mux := http.NewServeMux()
		mux.HandleFunc("/static/style.css", func(w http.ResponseWriter, r *http.Request) {
			if path.Clean(r.URL.Path) != "/static/style.css" {
				http.NotFound(w, r)
				return
			}
			css, err := webFS.ReadFile("web/style.css")
			if err != nil {
				http.Error(w, "missing stylesheet", http.StatusInternalServerError)
				return
			}
			w.Header().Set("Content-Type", "text/css; charset=utf-8")
			_, _ = w.Write(css)
		})
		mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
			if r.URL.Path != "/" {
				http.NotFound(w, r)
				return
			}
			w.Header().Set("Content-Type", "text/html; charset=utf-8")
			data := landingPageData{
				Title:          httpTitle,
				ContactAddress: contactAddress,
				MailtoHref:     "mailto:" + contactAddress,
			}
			if err := landingPageTemplate.Execute(w, data); err != nil {
				http.Error(w, "template render failed", http.StatusInternalServerError)
			}
		})
		server := &http.Server{Addr: httpAddr, Handler: mux, ReadHeaderTimeout: 5 * time.Second}
		log.Printf("http listening on %s", httpAddr)
		log.Fatal(server.ListenAndServe())
	}()

	smtpServer := smtp.NewServer(&backend{flag: flag})
	smtpServer.Addr = smtpAddr
	smtpServer.Domain = taskIP
	smtpServer.TLSConfig = tlsConfig
	smtpServer.AllowInsecureAuth = false
	smtpServer.ReadTimeout = 30 * time.Second
	smtpServer.WriteTimeout = 30 * time.Second
	smtpServer.MaxMessageBytes = maxMessageBytes
	smtpServer.MaxRecipients = 10

	listener, err := net.Listen("tcp", smtpAddr)
	if err != nil {
		log.Fatal(err)
	}
	defer listener.Close()

	log.Printf("smtp listening on %s", smtpAddr)
	log.Fatal(smtpServer.Serve(&captchaListener{Listener: listener}))
}

func doCaptcha(conn net.Conn) bool {
	a, b, err := randomAddends()
	if err != nil {
		log.Printf("captcha setup failed: %v", err)
		return false
	}

	if err := conn.SetDeadline(time.Now().Add(captchaTimeout)); err != nil {
		return false
	}

	question := fmt.Sprintf("Human SMTP gateway\r\nHuman check: what is %d + %d?\r\nAnswer: ", a, b)
	if _, err := io.WriteString(conn, question); err != nil {
		return false
	}

	reader := bufio.NewReader(conn)
	answer, err := reader.ReadString('\n')
	if err != nil {
		return false
	}

	if strings.TrimSpace(answer) != fmt.Sprintf("%d", a+b) {
		_, _ = io.WriteString(conn, "Nope. Humans only.\r\n")
		return false
	}

	if _, err := io.WriteString(conn, "OK. Handing connection to SMTP service.\r\n"); err != nil {
		return false
	}

	return conn.SetDeadline(time.Time{}) == nil
}

func randomAddends() (int, int, error) {
	a, err := rand.Int(rand.Reader, big.NewInt(40))
	if err != nil {
		return 0, 0, err
	}
	b, err := rand.Int(rand.Reader, big.NewInt(40))
	if err != nil {
		return 0, 0, err
	}
	return int(a.Int64()) + 10, int(b.Int64()) + 10, nil
}
