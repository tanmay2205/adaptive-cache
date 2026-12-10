// Command node runs one cache node (blueprint Phase 6).
//
//	node -addr 127.0.0.1:9000 -backend http://127.0.0.1:9001 \
//	     -policy LRU -capacity 10000 -mode items -shards 16
package main

import (
	"flag"
	"log"
	"net/http"
	"os"
	"time"

	"github.com/tanmay2205/adaptive-cache/cache/internal/policy"
	"github.com/tanmay2205/adaptive-cache/cache/internal/server"
	"github.com/tanmay2205/adaptive-cache/cache/internal/store"
	"github.com/tanmay2205/adaptive-cache/cache/internal/telemetry"
)

func main() {
	addr := flag.String("addr", "127.0.0.1:9000", "listen address")
	backendURL := flag.String("backend", "http://127.0.0.1:9001", "backend base URL")
	pol := flag.String("policy", "LRU", "eviction policy (one of FIFO, LFU, LRU, S3-FIFO, SIEVE)")
	capacity := flag.Int64("capacity", 10000, "capacity: items, or bytes with -mode bytes")
	mode := flag.String("mode", "items", "capacity unit: items or bytes")
	shards := flag.Int("shards", 16, "number of shards (Unit 6 setting, D-082)")
	sweep := flag.Duration("sweep", time.Second, "TTL sweep interval; 0 = lazy expiry only")
	noSingle := flag.Bool("no-singleflight", false, "turn singleflight off")
	telPath := flag.String("telemetry", "", "write telemetry events (CSV) to this file; empty = off")
	telBuf := flag.Int("telemetry-buffer", 65536, "telemetry buffer in events; a full buffer drops events")
	nodeID := flag.String("node-id", "node1", "node_id written in telemetry events")
	flag.Parse()

	if _, err := policy.New(*pol, 1); err != nil {
		log.Fatal(err)
	}
	m := store.CountItems
	switch *mode {
	case "items":
	case "bytes":
		m = store.CountBytes
	default:
		log.Fatalf("bad -mode %q", *mode)
	}
	st, err := store.New(store.Options{Shards: *shards, Capacity: *capacity, Mode: m,
		SweepInterval: *sweep,
		NewPolicy:     func(c int64) policy.Policy { p, _ := policy.New(*pol, c); return p }})
	if err != nil {
		log.Fatalf("store: %v (capacity must be at least the shard count)", err)
	}
	var tel *telemetry.Logger
	if *telPath != "" {
		f, err := os.Create(*telPath)
		if err != nil {
			log.Fatal(err)
		}
		// Rows are flushed whenever the queue runs empty, so the file is
		// complete once traffic stops, even if the process is then killed.
		tel = telemetry.New(f, *telBuf)
	}
	srv := server.New(server.Options{Store: st, BackendURL: *backendURL, NoSingle: *noSingle,
		Telemetry: tel, NodeID: *nodeID, Policy: *pol,
		Description: map[string]any{"policy": *pol, "capacity": *capacity, "mode": *mode,
			"shards": *shards, "singleflight": !*noSingle, "telemetry": *telPath != ""}})
	log.Printf("node on %s: %s, capacity %d %s, %d shards, backend %s", *addr, *pol, *capacity, *mode, *shards, *backendURL)
	log.Fatal(http.ListenAndServe(*addr, srv))
}
