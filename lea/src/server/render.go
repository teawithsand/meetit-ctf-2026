package main

import (
	"embed"
	"html/template"
	"net/http"
)

//go:embed templates/*.html
var templateFiles embed.FS

type pageData struct {
	Title              string
	Page               string
	Flash              string
	PublicUsername     string
	PublicPassword     string
	Session            *sessionView
	FlagNote           string
	SummaryStats       []summaryStat
	Alerts             []alertItem
	MaintenanceWindows []maintenanceWindow
	Telemetry          []telemetryMetric
	ArchiveChecks      []archiveCheck
	HandoverEntries    []handoverEntry
	ContractorNotes    []contractorNote
	MaintenancePlan    []planStep
}

type renderer struct {
	pages map[string]*template.Template
}

func mustNewRenderer() *renderer {
	pages := map[string]*template.Template{}
	for _, name := range []string{pageLanding, pageLogin, pageLogout, pageOverview, pageTelemetry, pageHandover, pageAdmin} {
		pages[name] = template.Must(template.ParseFS(templateFiles, "templates/base.html", "templates/"+name+".html"))
	}
	return &renderer{pages: pages}
}

func (app *application) renderPage(w http.ResponseWriter, status int, page string, data pageData) {
	tmpl, ok := app.renderer.pages[page]
	if !ok {
		http.Error(w, "template not configured", http.StatusInternalServerError)
		return
	}

	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	w.WriteHeader(status)
	if err := tmpl.ExecuteTemplate(w, "base", data); err != nil {
		app.logger.Printf("template render failed: %v", err)
	}
}
