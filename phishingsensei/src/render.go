package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
)

type renderPayload struct {
	Success         bool    `json:"success"`
	MSE             float64 `json:"mse"`
	DifferentPixels int     `json:"different_pixels"`
	Error           string  `json:"error"`
}

func (config *appConfig) renderAndCompare(htmlText string) (*renderPayload, error) {
	tempDir, err := os.MkdirTemp("", "phishingsensei-")
	if err != nil {
		return nil, err
	}
	defer os.RemoveAll(tempDir)

	htmlPath := filepath.Join(tempDir, "input.html")
	outputDir := filepath.Join(tempDir, "output")
	if err := os.WriteFile(htmlPath, []byte(strings.TrimSpace(htmlText)), 0o600); err != nil {
		return nil, err
	}
	if err := os.MkdirAll(outputDir, 0o755); err != nil {
		return nil, err
	}

	command := exec.Command(renderScript, htmlPath, outputDir, defaultTarget)
	stdout := &bytes.Buffer{}
	stderr := &bytes.Buffer{}
	command.Stdout = stdout
	command.Stderr = stderr
	if err := command.Run(); err != nil && stdout.Len() == 0 {
		message := strings.TrimSpace(stderr.String())
		if message == "" {
			message = "Render failed."
		}
		return nil, fmt.Errorf(message)
	}

	var payload renderPayload
	if err := json.Unmarshal(stdout.Bytes(), &payload); err != nil {
		message := strings.TrimSpace(stderr.String())
		if message == "" {
			message = strings.TrimSpace(stdout.String())
		}
		if message == "" {
			message = "Render failed."
		}
		return nil, fmt.Errorf(message)
	}
	return &payload, nil
}
