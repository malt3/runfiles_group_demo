// Bazel run and the image entrypoint both start in the main runfiles directory.
package main

import (
	"encoding/json"
	"fmt"
	"log"
	"os"
)

func readJSON(path string, dst any) {
	b, err := os.ReadFile(path)
	if err != nil {
		log.Fatal(err)
	}
	if err := json.Unmarshal(b, dst); err != nil {
		log.Fatal(err)
	}
}

func main() {
	var settings struct{ Locale string }
	var greetings map[string]string
	readJSON("resources/settings.json", &settings)
	readJSON("resources/greetings.json", &greetings)
	if len(os.Args) > 1 {
		settings.Locale = os.Args[1]
	}
	greeting, ok := greetings[settings.Locale]
	if !ok {
		log.Fatalf("unknown locale %q", settings.Locale)
	}
	fmt.Println(greeting)
}
