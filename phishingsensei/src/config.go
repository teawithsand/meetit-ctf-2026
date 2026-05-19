package main

import (
	"fmt"
	"os"
	"strconv"
	"strings"
)

const (
	viewportWidth  = 1280
	viewportHeight = 1024
	maxHTMLLength  = 131072
	maxBodyBytes   = 196608
	appRoot        = "/app"
	artifactsDir   = "/app/artifacts"
	templatePath   = "/app/templates/home.html"
	renderScript   = "/app/render-compare.sh"
	defaultTarget  = "/app/artifacts/target.png"
	cliInputHTML   = "/input/index.html"
	cliOutputDir   = "/output"
	cliRenderedPNG = "/output/rendered.png"
	cliDiffPNG     = "/output/diff.png"
)

type appConfig struct {
	flag         string
	thresholdRaw string
	threshold    float64
	listenAddr   string
}

func loadConfig() (*appConfig, error) {
	thresholdRaw := envOrDefault("THRESHOLD", "5.0")
	threshold, err := strconv.ParseFloat(thresholdRaw, 64)
	if err != nil {
		return nil, fmt.Errorf("invalid THRESHOLD %q: %w", thresholdRaw, err)
	}
	return &appConfig{
		flag:         strings.TrimSpace(os.Getenv("FLAG")),
		thresholdRaw: thresholdRaw,
		threshold:    threshold,
		listenAddr:   envOrDefault("APP_LISTEN_ADDR", "127.0.0.1:8080"),
	}, nil
}

func envOrDefault(key string, fallback string) string {
	value := strings.TrimSpace(os.Getenv(key))
	if value == "" {
		return fallback
	}
	return value
}
