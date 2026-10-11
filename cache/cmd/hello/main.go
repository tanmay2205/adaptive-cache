// Command hello is a throwaway smoke test for the Go toolchain (Unit 0).
// It serves GET /ping -> "pong". It is not the real cache node.
package main

import (
	"flag"
	"log"
	"net/http"
	"time"
)

// pingHandler replies "pong" to every request it receives.
func pingHandler(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Content-Type", "text/plain; charset=utf-8")
	_, _ = w.Write([]byte("pong"))
}

// newMux builds the router: it maps URL paths to handler functions.
func newMux() *http.ServeMux {
	mux := http.NewServeMux()
	mux.HandleFunc("/ping", pingHandler)
	return mux
}

func main() {
	addr := flag.String("addr", "127.0.0.1:8080", "address to listen on")
	flag.Parse()

	srv := &http.Server{
		Addr:              *addr,
		Handler:           newMux(),
		ReadHeaderTimeout: 5 * time.Second,
	}
	log.Printf("hello server listening on http://%s/ping", *addr)
	log.Fatal(srv.ListenAndServe())
}