package main

import (
	"log"
	"net"
	"os"
	"path/filepath"
	"strconv"
)

func main() {
	rateLimit := defaultRateLimit
	if raw := os.Getenv("RATE_LIMIT_BYTES_PER_SEC"); raw != "" {
		if parsed, err := strconv.Atoi(raw); err == nil && parsed > 0 {
			rateLimit = parsed
		}
	}
	streamPath := defaultStreamPath
	if raw := os.Getenv("STREAM_PATH"); raw != "" {
		streamPath = raw
	}
	stream, err := os.ReadFile(filepath.Clean(streamPath))
	if err != nil {
		log.Fatal(err)
	}
	if len(stream) == 0 {
		log.Fatal("stream asset is empty")
	}
	listener, err := net.Listen("tcp", defaultAddress)
	if err != nil {
		log.Fatal(err)
	}
	defer listener.Close()
	log.Printf("drainpipe listening on %s with %d bytes of pre-generated stream", defaultAddress, len(stream))
	for {
		conn, err := listener.Accept()
		if err != nil {
			log.Printf("accept failed: %v", err)
			continue
		}
		go serve(conn, stream, rateLimit)
	}
}