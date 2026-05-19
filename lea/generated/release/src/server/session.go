package main

import (
	"bytes"
	"crypto/sha256"
	"crypto/subtle"
	"encoding/base64"
	"encoding/hex"
	"net/http"
	"strings"
)

type sessionView struct {
	User    string
	Site    string
	IsAdmin bool
	Raw     []byte
}

func issueSessionCookie(message []byte, secret []byte) *http.Cookie {
	return &http.Cookie{
		Name:     cookieName,
		Value:    encodeSignedMessage(message, secret),
		Path:     "/",
		HttpOnly: true,
		SameSite: http.SameSiteLaxMode,
	}
}

func clearSessionCookie() *http.Cookie {
	return &http.Cookie{
		Name:     cookieName,
		Value:    "",
		Path:     "/",
		MaxAge:   -1,
		HttpOnly: true,
		SameSite: http.SameSiteLaxMode,
	}
}

func encodeSignedMessage(message []byte, secret []byte) string {
	encoded := base64.RawURLEncoding.EncodeToString(message)
	mac := signMessage(message, secret)
	return encoded + "." + hex.EncodeToString(mac)
}

func signMessage(message []byte, secret []byte) []byte {
	hasher := sha256.New()
	hasher.Write(secret)
	hasher.Write(message)
	return hasher.Sum(nil)
}

func readSession(r *http.Request, secret []byte) (*sessionView, bool) {
	cookie, err := r.Cookie(cookieName)
	if err != nil {
		return nil, false
	}

	message, ok := decodeAndVerify(cookie.Value, secret)
	if !ok {
		return nil, false
	}

	return &sessionView{
		User:    fieldValue(message, "user"),
		Site:    fieldValue(message, "site"),
		IsAdmin: hasAdminMarker(message),
		Raw:     message,
	}, true
}

func decodeAndVerify(cookieValue string, secret []byte) ([]byte, bool) {
	encoded, macHex, ok := strings.Cut(cookieValue, ".")
	if !ok {
		return nil, false
	}

	message, err := base64.RawURLEncoding.DecodeString(encoded)
	if err != nil {
		return nil, false
	}

	providedMAC, err := hex.DecodeString(macHex)
	if err != nil {
		return nil, false
	}

	expectedMAC := signMessage(message, secret)
	if len(providedMAC) != len(expectedMAC) || subtle.ConstantTimeCompare(providedMAC, expectedMAC) != 1 {
		return nil, false
	}

	return message, true
}

func fieldValue(message []byte, key string) string {
	prefix := []byte(key + "=")
	for _, part := range bytes.Split(message, []byte("&")) {
		if !bytes.HasPrefix(part, prefix) {
			continue
		}
		value := string(part[len(prefix):])
		if printableASCII(value) {
			return value
		}
	}
	return "unknown"
}

func hasAdminMarker(message []byte) bool {
	for _, part := range bytes.Split(message, []byte("&")) {
		if bytes.Equal(part, []byte("admin=1")) {
			return true
		}
	}
	return false
}

func printableASCII(value string) bool {
	if value == "" {
		return false
	}
	for _, r := range value {
		if r < 32 || r > 126 {
			return false
		}
	}
	return true
}
