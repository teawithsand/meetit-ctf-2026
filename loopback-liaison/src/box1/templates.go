package main

import (
	"embed"
	"html/template"
	"io"
)

//go:embed templates/home.html templates/robots.txt
var templateFS embed.FS

type templateSet struct {
	home   *template.Template
	robots []byte
}

func loadTemplates() (*templateSet, error) {
	home, err := template.ParseFS(templateFS, "templates/home.html")
	if err != nil {
		return nil, err
	}

	robots, err := templateFS.ReadFile("templates/robots.txt")
	if err != nil {
		return nil, err
	}

	return &templateSet{
		home:   home,
		robots: robots,
	}, nil
}

func (t *templateSet) renderHome(writer io.Writer) error {
	return t.home.Execute(writer, struct{}{})
}
