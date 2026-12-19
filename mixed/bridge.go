package main

import (
	"fmt"
	"log"
	"os"
	"os/exec"
)

func main() {
	fmt.Println("Go bridge")
	leaf := exec.Command("mixed/leaf")
	leaf.Stdout, leaf.Stderr = os.Stdout, os.Stderr
	if err := leaf.Run(); err != nil {
		log.Fatal(err)
	}
}
