package main

import (
	"crypto/aes"
	"crypto/cipher"
	"encoding/hex"
	"encoding/json"
	"errors"
	"html/template"
	"io"
	"log"
	"net/http"
	"os"
)

const (
	listenAddress    = ":80"
	maxPlaintextSize = 16
	targetPlaintext  = "GIVEFLAG"
	samplePlaintext  = "APPROVED"
	algorithmName    = "AES-256-GCM"
	sourcePath       = "/app/server.go"
	templatePath     = "/app/templates/index.html"
)

var reusedNonce = make([]byte, 12)

type service struct {
	aead         cipher.AEAD
	flag         string
	docsTemplate *template.Template
}

type docsPageData struct {
	Algorithm       string
	Overview        string
	SampleStatus    string
	SampleEndpoint  string
	SealEndpoint    string
	SubmitEndpoint  string
	SourceEndpoint  string
	SealRequestBody string
	SubmitRequest   string
}

type sealRequest struct {
	Plaintext string `json:"plaintext"`
}

type submitRequest struct {
	Ciphertext string `json:"ciphertext"`
	Tag        string `json:"tag"`
}

type tokenResponse struct {
	Ciphertext string `json:"ciphertext"`
	Tag        string `json:"tag"`
}

func main() {
	key, err := loadKey()
	if err != nil {
		log.Fatal(err)
	}
	block, err := aes.NewCipher(key)
	if err != nil {
		log.Fatal(err)
	}
	aead, err := cipher.NewGCM(block)
	if err != nil {
		log.Fatal(err)
	}
	docsTemplate, err := template.ParseFiles(templatePath)
	if err != nil {
		log.Fatal(err)
	}
	flag := os.Getenv("FLAG")
	if flag == "" {
		flag = "FLAG{development_flag}"
	}
	svc := &service{aead: aead, flag: flag, docsTemplate: docsTemplate}
	mux := http.NewServeMux()
	mux.HandleFunc("/", svc.handleIndex)
	mux.HandleFunc("/source/server.go", svc.handleSource)
	mux.HandleFunc("/api/sample", svc.handleSample)
	mux.HandleFunc("/api/seal", svc.handleSeal)
	mux.HandleFunc("/api/submit", svc.handleSubmit)
	log.Printf("galois-reuse listening on %s", listenAddress)
	if err := http.ListenAndServe(listenAddress, logRequests(mux)); err != nil {
		log.Fatal(err)
	}
}

func loadKey() ([]byte, error) {
	raw := os.Getenv("KEY_HEX")
	if raw == "" {
		return nil, errors.New("KEY_HEX is required")
	}
	key, err := hex.DecodeString(raw)
	if err != nil {
		return nil, errors.New("KEY_HEX must be valid hex")
	}
	if len(key) != 32 {
		return nil, errors.New("KEY_HEX must decode to exactly 32 bytes")
	}
	return key, nil
}

func logRequests(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		log.Printf("%s %s", r.Method, r.URL.Path)
		next.ServeHTTP(w, r)
	})
}

func (svc *service) handleIndex(w http.ResponseWriter, r *http.Request) {
	if r.URL.Path != "/" {
		http.NotFound(w, r)
		return
	}
	if r.Method != http.MethodGet {
		methodNotAllowed(w)
		return
	}
	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	w.WriteHeader(http.StatusOK)
	if err := svc.docsTemplate.Execute(w, docsPageData{
		Algorithm:       algorithmName,
		Overview:        "Issue and verify compact status tokens protected with AES-GCM.",
		SampleStatus:    samplePlaintext,
		SampleEndpoint:  "/api/sample",
		SealEndpoint:    "/api/seal",
		SubmitEndpoint:  "/api/submit",
		SourceEndpoint:  "/source/server.go",
		SealRequestBody: `{"plaintext":"hex"}`,
		SubmitRequest:   `{"ciphertext":"hex","tag":"hex"}`,
	}); err != nil {
		log.Printf("template render failed: %v", err)
	}
}

func (svc *service) handleSource(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		methodNotAllowed(w)
		return
	}
	http.ServeFile(w, r, sourcePath)
}

func (svc *service) handleSample(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		methodNotAllowed(w)
		return
	}
	response := svc.sealResponse([]byte(samplePlaintext))
	writeJSON(w, http.StatusOK, map[string]any{
		"algorithm": responseAlgorithm(),
		"plaintext": samplePlaintext,
		"token":     response,
	})
}

func (svc *service) handleSeal(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		methodNotAllowed(w)
		return
	}
	var request sealRequest
	if err := decodeJSON(w, r, &request); err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}
	plaintext, err := decodePlaintext(request.Plaintext)
	if err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}
	writeJSON(w, http.StatusOK, svc.sealResponse(plaintext))
}

func (svc *service) handleSubmit(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		methodNotAllowed(w)
		return
	}
	var request submitRequest
	if err := decodeJSON(w, r, &request); err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}
	ciphertext, tag, err := decodeTokenParts(request.Ciphertext, request.Tag)
	if err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}
	plaintext, err := svc.open(ciphertext, tag)
	if err != nil || string(plaintext) != targetPlaintext {
		writeJSON(w, http.StatusOK, map[string]string{"result": "Invalid"})
		return
	}
	writeJSON(w, http.StatusOK, map[string]string{"flag": svc.flag})
}

func decodeJSON(w http.ResponseWriter, r *http.Request, target any) error {
	r.Body = http.MaxBytesReader(w, r.Body, 1024)
	defer r.Body.Close()
	decoder := json.NewDecoder(r.Body)
	decoder.DisallowUnknownFields()
	if err := decoder.Decode(target); err != nil {
		return errors.New("invalid JSON body")
	}
	var extra json.RawMessage
	if err := decoder.Decode(&extra); err != io.EOF {
		return errors.New("request body must contain a single JSON object")
	}
	return nil
}

func decodePlaintext(raw string) ([]byte, error) {
	plaintext, err := hex.DecodeString(raw)
	if err != nil {
		return nil, errors.New("plaintext must be valid hex")
	}
	if len(plaintext) == 0 {
		return nil, errors.New("plaintext must not be empty")
	}
	if len(plaintext) > maxPlaintextSize {
		return nil, errors.New("plaintext must be at most 16 bytes")
	}
	return plaintext, nil
}

func decodeTokenParts(ciphertextHex string, tagHex string) ([]byte, []byte, error) {
	ciphertext, err := hex.DecodeString(ciphertextHex)
	if err != nil {
		return nil, nil, errors.New("ciphertext must be valid hex")
	}
	tag, err := hex.DecodeString(tagHex)
	if err != nil {
		return nil, nil, errors.New("tag must be valid hex")
	}
	if len(ciphertext) == 0 {
		return nil, nil, errors.New("ciphertext must not be empty")
	}
	if len(ciphertext) > maxPlaintextSize {
		return nil, nil, errors.New("ciphertext must be at most 16 bytes")
	}
	if len(tag) != 16 {
		return nil, nil, errors.New("tag must be exactly 16 bytes")
	}
	return ciphertext, tag, nil
}

func (svc *service) sealResponse(plaintext []byte) tokenResponse {
	ciphertext, tag := svc.seal(plaintext)
	return tokenResponse{
		Ciphertext: hex.EncodeToString(ciphertext),
		Tag:        hex.EncodeToString(tag),
	}
}

func (svc *service) seal(plaintext []byte) ([]byte, []byte) {
	sealed := svc.aead.Seal(nil, reusedNonce, plaintext, nil)
	split := len(sealed) - svc.aead.Overhead()
	ciphertext := append([]byte(nil), sealed[:split]...)
	tag := append([]byte(nil), sealed[split:]...)
	return ciphertext, tag
}

func (svc *service) open(ciphertext []byte, tag []byte) ([]byte, error) {
	sealed := make([]byte, 0, len(ciphertext)+len(tag))
	sealed = append(sealed, ciphertext...)
	sealed = append(sealed, tag...)
	return svc.aead.Open(nil, reusedNonce, sealed, nil)
}

func responseAlgorithm() string {
	return algorithmName
}

func methodNotAllowed(w http.ResponseWriter) {
	writeError(w, http.StatusMethodNotAllowed, "method not allowed")
}

func writeError(w http.ResponseWriter, status int, message string) {
	writeJSON(w, status, map[string]string{"error": message})
}

func writeJSON(w http.ResponseWriter, status int, value any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	if err := json.NewEncoder(w).Encode(value); err != nil {
		log.Printf("response encode failed: %v", err)
	}
}