package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"path"
	"strconv"
	"strings"

	"os"
)

func (config *appConfig) handleHome(writer http.ResponseWriter, request *http.Request) {
	if request.URL.Path != "/" {
		http.NotFound(writer, request)
		return
	}
	if request.Method != http.MethodGet {
		writer.Header().Set("Allow", http.MethodGet)
		http.Error(writer, http.StatusText(http.StatusMethodNotAllowed), http.StatusMethodNotAllowed)
		return
	}
	page, err := os.ReadFile(templatePath)
	if err != nil {
		http.Error(writer, http.StatusText(http.StatusInternalServerError), http.StatusInternalServerError)
		return
	}
	html := string(page)
	html = strings.ReplaceAll(html, "{{ viewport_width }}", strconv.Itoa(viewportWidth))
	html = strings.ReplaceAll(html, "{{ viewport_height }}", strconv.Itoa(viewportHeight))
	html = strings.ReplaceAll(html, "{{ threshold }}", config.thresholdRaw)
	writer.Header().Set("Content-Type", "text/html; charset=utf-8")
	_, _ = writer.Write([]byte(html))
}

func (config *appConfig) handleArtifact(writer http.ResponseWriter, request *http.Request) {
	if !strings.HasPrefix(request.URL.Path, "/artifacts/") {
		http.NotFound(writer, request)
		return
	}
	if request.Method != http.MethodGet && request.Method != http.MethodHead {
		writer.Header().Set("Allow", "GET, HEAD")
		http.Error(writer, http.StatusText(http.StatusMethodNotAllowed), http.StatusMethodNotAllowed)
		return
	}
	artifactName := path.Base(request.URL.Path)
	switch artifactName {
	case "base.html", "target.png", "verifier-image.tar.gz":
	default:
		http.NotFound(writer, request)
		return
	}
	http.ServeFile(writer, request, artifactsDir+"/"+artifactName)
}

func (config *appConfig) handleSubmit(writer http.ResponseWriter, request *http.Request) {
	if request.URL.Path != "/api/submit" {
		http.NotFound(writer, request)
		return
	}
	if request.Method != http.MethodPost {
		writer.Header().Set("Allow", http.MethodPost)
		http.Error(writer, http.StatusText(http.StatusMethodNotAllowed), http.StatusMethodNotAllowed)
		return
	}

	rawHTML, oversized, err := extractHTML(writer, request)
	if oversized {
		writeJSON(writer, http.StatusRequestEntityTooLarge, map[string]any{"success": false, "error": "Submission is too large."})
		return
	}
	if err != nil {
		writeJSON(writer, http.StatusBadRequest, map[string]any{"success": false, "error": err.Error()})
		return
	}

	payload, statusCode := config.evaluateHTML(rawHTML)
	writeJSON(writer, statusCode, payload)
}

func extractHTML(writer http.ResponseWriter, request *http.Request) (string, bool, error) {
	request.Body = http.MaxBytesReader(writer, request.Body, maxBodyBytes)
	contentType := strings.ToLower(request.Header.Get("Content-Type"))
	if strings.Contains(contentType, "application/json") {
		var payload map[string]any
		decoder := json.NewDecoder(request.Body)
		if err := decoder.Decode(&payload); err != nil {
			var maxBytesError *http.MaxBytesError
			if errors.As(err, &maxBytesError) {
				return "", true, nil
			}
			return "", false, fmt.Errorf("Missing html field.")
		}
		htmlValue, _ := payload["html"].(string)
		return normalizeHTML(htmlValue)
	}
	if strings.Contains(contentType, "multipart/form-data") {
		if err := request.ParseMultipartForm(maxBodyBytes); err != nil {
			var maxBytesError *http.MaxBytesError
			if errors.As(err, &maxBytesError) {
				return "", true, nil
			}
			return "", false, fmt.Errorf("Missing html field.")
		}
		file, _, err := request.FormFile("html_file")
		if err == nil {
			defer file.Close()
			content, readErr := io.ReadAll(file)
			if readErr != nil {
				return "", false, fmt.Errorf("Failed to read uploaded HTML file.")
			}
			return normalizeHTML(string(content))
		}
		return normalizeHTML(request.FormValue("html"))
	}
	if err := request.ParseForm(); err != nil {
		var maxBytesError *http.MaxBytesError
		if errors.As(err, &maxBytesError) {
			return "", true, nil
		}
		return "", false, fmt.Errorf("Missing html field.")
	}
	return normalizeHTML(request.Form.Get("html"))
}

func normalizeHTML(rawHTML string) (string, bool, error) {
	htmlText := strings.TrimSpace(rawHTML)
	if rawHTML == "" {
		return "", false, fmt.Errorf("Missing html field.")
	}
	if htmlText == "" {
		return "", false, fmt.Errorf("HTML cannot be empty.")
	}
	if len(htmlText) > maxHTMLLength {
		return "", false, fmt.Errorf("HTML exceeds the allowed size.")
	}
	if !strings.Contains(strings.ToLower(htmlText), "<html") {
		return "", false, fmt.Errorf("HTML document must include an <html> element.")
	}
	return htmlText, false, nil
}

func (config *appConfig) evaluateHTML(htmlText string) (map[string]any, int) {
	payload, err := config.renderAndCompare(htmlText)
	if err != nil {
		return map[string]any{"success": false, "error": err.Error()}, http.StatusInternalServerError
	}
	if payload.MSE <= config.threshold {
		response := map[string]any{"success": true, "mse": payload.MSE}
		if config.flag != "" {
			response["flag"] = config.flag
		}
		return response, http.StatusOK
	}
	return map[string]any{
		"success": false,
		"mse":     payload.MSE,
		"error":   "Rendered output does not match the reference frame.",
	}, http.StatusOK
}
