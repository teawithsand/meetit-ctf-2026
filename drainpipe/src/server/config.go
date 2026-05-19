package main

import "time"

const (
	defaultAddress           = ":5555"
	defaultStreamPath        = "/app/stream.log"
	defaultRateLimit         = 50 * 1024
	writeSliceInterval       = 100 * time.Millisecond
	connectionLifetime       = 5 * time.Minute
	writeDeadlineWindow      = 5 * time.Second
)