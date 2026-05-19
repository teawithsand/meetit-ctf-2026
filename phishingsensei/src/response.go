package main

import (
	"encoding/json"
	"net/http"
)

func writeJSON(writer http.ResponseWriter, statusCode int, payload map[string]any) {
	writer.Header().Set("Content-Type", "application/json")
	writer.WriteHeader(statusCode)
	encoder := json.NewEncoder(writer)
	_ = encoder.Encode(payload)
}
