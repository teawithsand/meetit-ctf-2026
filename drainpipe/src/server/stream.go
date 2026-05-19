package main

import (
	"errors"
	"net"
	"time"
)

type streamState struct {
	stream     []byte
	rateLimit  int
	expiresAt  time.Time
	connection string
}

func serve(conn net.Conn, stream []byte, rateLimit int) {
	defer conn.Close()
	state := streamState{
		stream:     stream,
		rateLimit:  rateLimit,
		expiresAt:  time.Now().Add(connectionLifetime),
		connection: conn.RemoteAddr().String(),
	}
	for {
		payload, ok := state.nextChunk()
		if !ok {
			return
		}
		if err := state.writeRateLimited(conn, payload); err != nil {
			return
		}
	}
}

func (s streamState) nextChunk() ([]byte, bool) {
	if time.Now().After(s.expiresAt) {
		return nil, false
	}
	if len(s.stream) == 0 {
		return nil, false
	}
	return s.stream, true
}

func (s streamState) writeRateLimited(conn net.Conn, payload []byte) error {
	if time.Now().After(s.expiresAt) {
		return errors.New("connection lifetime exceeded")
	}
	allowance := s.rateLimit / 10
	if allowance <= 0 {
		allowance = s.rateLimit
	}
	tokens := allowance
	ticker := time.NewTicker(writeSliceInterval)
	defer ticker.Stop()
	for offset := 0; offset < len(payload); {
		if time.Now().After(s.expiresAt) {
			return errors.New("connection lifetime exceeded")
		}
		if tokens == 0 {
			<-ticker.C
			tokens = allowance
		}
		chunkSize := min(tokens, len(payload)-offset)
		deadline := minTime(time.Now().Add(writeDeadlineWindow), s.expiresAt)
		if err := conn.SetWriteDeadline(deadline); err != nil {
			return err
		}
		written, err := conn.Write(payload[offset : offset+chunkSize])
		if err != nil {
			return err
		}
		offset += written
		tokens -= written
	}
	return nil
}