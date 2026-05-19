package main

import (
	"fmt"
	"net/http"
	"os"
	"strings"
)

func (app *application) handleLanding(w http.ResponseWriter, r *http.Request) {
	if r.URL.Path != "/" {
		http.NotFound(w, r)
		return
	}

	session, _ := readSession(r, app.config.SessionSecret)
	app.renderPage(w, http.StatusOK, pageLanding, pageData{
		Title:           "Regional Operations Console",
		Page:            pageLanding,
		PublicUsername:  publicUsername,
		PublicPassword:  publicPassword,
		Session:         session,
		SummaryStats:    app.portal.SummaryStats,
		Alerts:          app.portal.Alerts,
		MaintenancePlan: app.portal.MaintenancePlan,
	})
}

func (app *application) handleLogin(w http.ResponseWriter, r *http.Request) {
	switch r.Method {
	case http.MethodGet:
		app.renderPage(w, http.StatusOK, pageLogin, pageData{
			Title: "Operator Sign-In",
			Page:  pageLogin,
		})
	case http.MethodPost:
		if err := r.ParseForm(); err != nil {
			app.renderPage(w, http.StatusBadRequest, pageLogin, pageData{
				Title: "Operator Sign-In",
				Page:  pageLogin,
				Flash: "Sign-in details could not be processed.",
			})
			return
		}

		username := strings.TrimSpace(r.Form.Get("username"))
		password := r.Form.Get("password")
		if username != publicUsername || password != publicPassword {
			app.renderPage(w, http.StatusUnauthorized, pageLogin, pageData{
				Title: "Operator Sign-In",
				Page:  pageLogin,
				Flash: "Credentials were not recognized for the shared operator desk.",
			})
			return
		}

		message := []byte(fmt.Sprintf("user=%s&site=%s&role=viewer", publicUsername, publicSite))
		http.SetCookie(w, issueSessionCookie(message, app.config.SessionSecret))
		http.Redirect(w, r, "/overview", http.StatusSeeOther)
	default:
		http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
	}
}

func (app *application) handleLogout(w http.ResponseWriter, r *http.Request) {
	switch r.Method {
	case http.MethodGet, http.MethodPost:
		http.SetCookie(w, clearSessionCookie())
		app.renderPage(w, http.StatusOK, pageLogout, pageData{
			Title: "Signed Out",
			Page:  pageLogout,
		})
	default:
		http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
	}
}

func (app *application) handleOverview(w http.ResponseWriter, r *http.Request, session *sessionView) {
	app.renderPage(w, http.StatusOK, pageOverview, pageData{
		Title:              "Operations Overview",
		Page:               pageOverview,
		Session:            session,
		SummaryStats:       app.portal.SummaryStats,
		Alerts:             app.portal.Alerts,
		MaintenancePlan:    app.portal.MaintenancePlan,
		MaintenanceWindows: app.portal.MaintenanceWindows,
	})
}

func (app *application) handleTelemetry(w http.ResponseWriter, r *http.Request, session *sessionView) {
	app.renderPage(w, http.StatusOK, pageTelemetry, pageData{
		Title:         "Telemetry Review",
		Page:          pageTelemetry,
		Session:       session,
		Telemetry:     app.portal.Telemetry,
		ArchiveChecks: app.portal.ArchiveChecks,
	})
}

func (app *application) handleHandover(w http.ResponseWriter, r *http.Request, session *sessionView) {
	app.renderPage(w, http.StatusOK, pageHandover, pageData{
		Title:           "Shift Handover",
		Page:            pageHandover,
		Session:         session,
		HandoverEntries: app.portal.HandoverEntries,
		ContractorNotes: app.portal.ContractorNotes,
		MaintenancePlan: app.portal.MaintenancePlan,
	})
}

func (app *application) handleAdmin(w http.ResponseWriter, r *http.Request, session *sessionView) {
	if !session.IsAdmin {
		http.Error(w, "restricted maintenance note", http.StatusForbidden)
		return
	}

	flagBytes, err := os.ReadFile(app.config.FlagPath)
	if err != nil {
		http.Error(w, "maintenance note unavailable", http.StatusInternalServerError)
		return
	}

	app.renderPage(w, http.StatusOK, pageAdmin, pageData{
		Title:           "Maintenance Digest",
		Page:            pageAdmin,
		Session:         session,
		FlagNote:        strings.TrimSpace(string(flagBytes)),
		MaintenancePlan: app.portal.MaintenancePlan,
		ContractorNotes: app.portal.ContractorNotes,
	})
}
