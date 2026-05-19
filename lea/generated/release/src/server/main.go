package main

import "log"

func main() {
	config := loadConfigFromEnv()
	app := newApplication(config)
	app.logger.Printf("operations backend listening on :%s", config.Port)
	log.Fatal(app.server.ListenAndServe())
}

