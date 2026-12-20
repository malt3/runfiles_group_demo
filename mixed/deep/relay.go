package main

import (
	"fmt"
	"log"
	"os"
	"syscall"
)

func main() {
	fmt.Println("Go")
	const next = "mixed/deep/js_/js"
	log.Fatal(syscall.Exec(next, []string{next}, os.Environ()))
}
