package main

import (
	"bytes"
	"crypto/sha256"
	"embed"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"html/template"
	"io"
	"io/fs"
	"log"
	"net/http"
	"os"
	"strings"
)

const (
	listenAddress    = ":80"
	blockSize        = 16
	maxRequestBytes  = 1024
	templateFilePath = "templates/index.html"
)

//go:embed templates/index.html static/app.css static/loophash.js
var embeddedFiles embed.FS

var roundConstants = buildRoundConstants()

type appConfig struct {
	flag            string
	targetDigest    [blockSize]byte
	targetDigestHex string
	pageTemplate    *template.Template
	staticFS        fs.FS
}

type pageData struct {
	TargetDigest string
	SourcePath   string
}

type verifyRequest struct {
	Message string `json:"message"`
}

func main() {
	config, err := loadConfig()
	if err != nil {
		log.Fatal(err)
	}

	mux := http.NewServeMux()
	mux.HandleFunc("/", config.handleIndex)
	mux.HandleFunc("/verify", config.handleVerify)
	mux.Handle("/static/", http.StripPrefix("/static/", http.FileServerFS(config.staticFS)))

	server := &http.Server{
		Addr:    listenAddress,
		Handler: logRequests(mux),
	}

	log.Printf("js-actual-hash listening on %s", listenAddress)
	log.Fatal(server.ListenAndServe())
}

func loadConfig() (*appConfig, error) {
	targetDigestHex := strings.TrimSpace(os.Getenv("TARGET_DIGEST_HEX"))
	if targetDigestHex == "" {
		return nil, errors.New("TARGET_DIGEST_HEX is required")
	}
	targetDigestRaw, err := hex.DecodeString(targetDigestHex)
	if err != nil {
		return nil, fmt.Errorf("TARGET_DIGEST_HEX must be valid hex: %w", err)
	}
	if len(targetDigestRaw) != blockSize {
		return nil, fmt.Errorf("TARGET_DIGEST_HEX must decode to exactly %d bytes", blockSize)
	}

	pageTemplate, err := template.ParseFS(embeddedFiles, templateFilePath)
	if err != nil {
		return nil, fmt.Errorf("parse template: %w", err)
	}
	staticFS, err := fs.Sub(embeddedFiles, "static")
	if err != nil {
		return nil, fmt.Errorf("load static files: %w", err)
	}

	var targetDigest [blockSize]byte
	copy(targetDigest[:], targetDigestRaw)

	return &appConfig{
		flag:            envOrDefault("FLAG", "FLAG{dev_flag}"),
		targetDigest:    targetDigest,
		targetDigestHex: strings.ToLower(targetDigestHex),
		pageTemplate:    pageTemplate,
		staticFS:        staticFS,
	}, nil
}

func envOrDefault(key string, fallback string) string {
	value := strings.TrimSpace(os.Getenv(key))
	if value == "" {
		return fallback
	}
	return value
}

func logRequests(next http.Handler) http.Handler {
	return http.HandlerFunc(func(writer http.ResponseWriter, request *http.Request) {
		log.Printf("%s %s", request.Method, request.URL.Path)
		next.ServeHTTP(writer, request)
	})
}

func (config *appConfig) handleIndex(writer http.ResponseWriter, request *http.Request) {
	if request.URL.Path != "/" {
		http.NotFound(writer, request)
		return
	}
	if request.Method != http.MethodGet {
		writeJSON(writer, http.StatusMethodNotAllowed, map[string]any{"error": "method not allowed"})
		return
	}
	writer.Header().Set("Content-Type", "text/html; charset=utf-8")
	if err := config.pageTemplate.Execute(writer, pageData{
		TargetDigest: config.targetDigestHex,
		SourcePath:   "/static/loophash.js",
	}); err != nil {
		log.Printf("template execution failed: %v", err)
	}
}

func (config *appConfig) handleVerify(writer http.ResponseWriter, request *http.Request) {
	if request.Method != http.MethodPost {
		writeJSON(writer, http.StatusMethodNotAllowed, map[string]any{"error": "method not allowed"})
		return
	}

	var payload verifyRequest
	if err := decodeJSON(writer, request, &payload); err != nil {
		writeJSON(writer, http.StatusBadRequest, map[string]any{"success": false, "error": err.Error()})
		return
	}

	message, err := decodeMessageHex(payload.Message)
	if err != nil {
		writeJSON(writer, http.StatusBadRequest, map[string]any{"success": false, "error": err.Error()})
		return
	}

	digest := loopyHash(message)
	digestHex := hex.EncodeToString(digest[:])
	if bytes.Equal(digest[:], config.targetDigest[:]) {
		writeJSON(writer, http.StatusOK, map[string]any{
			"success": true,
			"flag":    config.flag,
			"digest":  digestHex,
		})
		return
	}

	writeJSON(writer, http.StatusOK, map[string]any{
		"success":       false,
		"digest":        digestHex,
		"target_digest": config.targetDigestHex,
		"message":       fmt.Sprintf("Digest mismatch: %s != %s", digestHex, config.targetDigestHex),
	})
}

func decodeJSON(writer http.ResponseWriter, request *http.Request, target any) error {
	request.Body = http.MaxBytesReader(writer, request.Body, maxRequestBytes)
	defer request.Body.Close()
	decoder := json.NewDecoder(request.Body)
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

func decodeMessageHex(raw string) ([]byte, error) {
	trimmed := strings.TrimSpace(raw)
	if trimmed == "" {
		return nil, errors.New("message must be provided as 32 hex characters")
	}
	decoded, err := hex.DecodeString(trimmed)
	if err != nil {
		return nil, errors.New("message must be valid hex")
	}
	if len(decoded) != blockSize {
		return nil, fmt.Errorf("message must decode to exactly %d bytes", blockSize)
	}
	return decoded, nil
}

func writeJSON(writer http.ResponseWriter, statusCode int, payload map[string]any) {
	writer.Header().Set("Content-Type", "application/json")
	writer.WriteHeader(statusCode)
	_ = json.NewEncoder(writer).Encode(payload)
}

func buildRoundConstants() [64][blockSize]byte {
	var constants [64][blockSize]byte
	for index := 0; index < len(constants); index++ {
		digest := sha256.Sum256([]byte(fmt.Sprintf("round_%d", index)))
		copy(constants[index][:], digest[:blockSize])
	}
	return constants
}

func loopyHash(message []byte) [blockSize]byte {
	padded := looppad(message)
	var state [blockSize]byte
	for offset := 0; offset < len(padded); offset += blockSize {
		var block [blockSize]byte
		copy(block[:], padded[offset:offset+blockSize])
		state = compress(state, block)
	}
	return state
}

func looppad(message []byte) []byte {
	originalLength := uint64(len(message) * 8)
	padded := make([]byte, 0, len(message)+blockSize)
	padded = append(padded, message...)
	padded = append(padded, 0x80)
	for (len(padded)+8)%blockSize != 0 {
		padded = append(padded, 0x00)
	}
	for shift := 56; shift >= 0; shift -= 8 {
		padded = append(padded, byte(originalLength>>shift))
	}
	return padded
}

func compress(state [blockSize]byte, block [blockSize]byte) [blockSize]byte {
	current := state
	for roundIndex := 0; roundIndex < len(roundConstants); roundIndex++ {
		for index := 0; index < blockSize; index++ {
			current[index] ^= block[index] ^ roundConstants[roundIndex][index]
		}
		for index := 0; index < blockSize; index++ {
			current[index] = gfMul(current[index], 7) ^ 0x5A
		}
		current = permute(current)
	}
	return current
}

func permute(state [blockSize]byte) [blockSize]byte {
	var rotated [blockSize]byte
	for index := 0; index < blockSize; index++ {
		rotated[index] = state[(index+2)%blockSize]
	}
	return rotated
}

func gfMul(a byte, b byte) byte {
	var product byte
	multiplicand := a
	multiplier := b
	for range 8 {
		if multiplier&1 == 1 {
			product ^= multiplicand
		}
		carry := multiplicand & 0x80
		multiplicand <<= 1
		if carry != 0 {
			multiplicand ^= 0x1B
		}
		multiplier >>= 1
	}
	return product
}