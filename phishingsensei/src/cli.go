package main

import (
	"fmt"
	"io"
	"os"
	"os/exec"
)

func writeUsage(writer io.Writer) {
	_, _ = fmt.Fprintln(writer, "Usage:")
	_, _ = fmt.Fprintln(writer, "  phishingsensei serve")
	_, _ = fmt.Fprintln(writer, "  phishingsensei check")
	_, _ = fmt.Fprintln(writer, "  phishingsensei render-html")
}

func runCheckCommand() error {
	if err := os.MkdirAll(cliOutputDir, 0o755); err != nil {
		return err
	}
	command := exec.Command(renderScript, cliInputHTML, cliOutputDir, defaultTarget)
	command.Stdout = os.Stdout
	command.Stderr = os.Stderr
	return command.Run()
}

func runRenderHTMLCommand() error {
	if err := os.MkdirAll(cliOutputDir, 0o755); err != nil {
		return err
	}
	command := exec.Command(appRoot+"/render-html.sh", cliInputHTML, cliRenderedPNG)
	command.Stdout = os.Stdout
	command.Stderr = os.Stderr
	return command.Run()
}
