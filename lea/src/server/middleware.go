package main

import "net/http"

type authedHandler func(http.ResponseWriter, *http.Request, *sessionView)

func (app *application) requireSession(next authedHandler) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		session, ok := readSession(r, app.config.SessionSecret)
		if !ok {
			http.Redirect(w, r, "/login", http.StatusSeeOther)
			return
		}
		next(w, r, session)
	}
}
