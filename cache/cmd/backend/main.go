// Command backend runs the fake slow database (blueprint Phase 6).
//
//	backend -addr :9001 -delays 5ms,20ms,100ms -jitter 0.1
package main

import (
	"flag"
	"log"
	"net/http"
	"strings"
	"time"

	"github.com/tanmay2205/adaptive-cache/cache/internal/backend"
)

func main() {
	addr := flag.String("addr", "127.0.0.1:9001", "listen address")
	delays := flag.String("delays", "5ms,20ms,100ms", "base delay per cost class, comma-separated")
	jitter := flag.Float64("jitter", 0.1, "uniform jitter as a fraction of the delay")
	size := flag.Int("size", 100, "value size when the request gives none")
	flag.Parse()
	var ds []time.Duration
	for _, s := range strings.Split(*delays, ",") {
		d, err := time.ParseDuration(strings.TrimSpace(s))
		if err != nil || d < 0 {
			log.Fatalf("bad delay %q", s)
		}
		ds = append(ds, d)
	}
	b := backend.New(backend.Options{Delays: ds, Jitter: *jitter, DefaultSize: *size})
	log.Printf("backend on %s, delays %v, jitter %.2f", *addr, ds, *jitter)
	log.Fatal(http.ListenAndServe(*addr, b.Handler()))
}
