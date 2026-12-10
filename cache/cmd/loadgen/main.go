// Command loadgen replays a trace against a node and appends one row in the
// blueprint Results CSV schema (section 3.4).
//
//	loadgen -node http://127.0.0.1:9000 -trace W1.csv -mode replay \
//	        -experiment E0 -workload W1 -policy LRU -frac 0.01 -out results.csv
package main

import (
	"encoding/csv"
	"encoding/json"
	"flag"
	"fmt"
	"log"
	"net/http"
	"os"
	"time"

	"github.com/tanmay2205/adaptive-cache/cache/internal/loadgen"
)

var header = []string{"experiment_id", "workload", "policy", "cache_size_frac", "seed",
	"hit_ratio", "byte_hit_ratio", "p50", "p95", "p99", "throughput", "cpu_pct", "mem_mb",
	"prefetch_accuracy", "wasted_bytes", "notes"}

type nodeMetrics struct {
	CPUSeconds float64
	HeapBytes  int64
}

func readMetrics(base string) (nodeMetrics, error) {
	var m nodeMetrics
	resp, err := http.Get(base + "/metrics")
	if err != nil {
		return m, err
	}
	defer resp.Body.Close()
	return m, json.NewDecoder(resp.Body).Decode(&m)
}

func main() {
	var cfg loadgen.Config
	flag.StringVar(&cfg.Node, "node", "http://127.0.0.1:9000", "node base URL")
	flag.StringVar(&cfg.Mode, "mode", "replay", "replay, open or closed")
	flag.Float64Var(&cfg.Rate, "rate", 0, "open mode: requests per second")
	flag.IntVar(&cfg.Workers, "workers", 64, "open/closed: concurrent clients")
	flag.Float64Var(&cfg.Warmup, "warmup", 0.1, "fraction of requests not counted")
	flag.IntVar(&cfg.Limit, "limit", 0, "use only the first N requests (0 = all)")
	tracePath := flag.String("trace", "", "trace CSV (common format)")
	out := flag.String("out", "", "append a Results CSV row here (header written if new)")
	exp := flag.String("experiment", "", "experiment_id")
	workload := flag.String("workload", "", "workload name")
	pol := flag.String("policy", "", "policy name (as configured on the node)")
	frac := flag.String("frac", "", "cache_size_frac")
	seed := flag.String("seed", "", "seed (empty for deterministic runs)")
	notes := flag.String("notes", "", "notes column")
	flag.Parse()

	tr, err := loadgen.ReadTrace(*tracePath)
	if err != nil {
		log.Fatal(err)
	}
	before, err := readMetrics(cfg.Node)
	if err != nil {
		log.Fatalf("node not reachable: %v", err)
	}
	wall := time.Now()
	res, err := loadgen.Run(cfg, tr)
	if err != nil {
		log.Fatal(err)
	}
	elapsed := time.Since(wall)
	after, _ := readMetrics(cfg.Node)
	// cpu_pct: node process CPU time (OS count, user + kernel, D-098) / wall
	// time of the whole run x 100 (may exceed 100 on several cores).
	// mem_mb: Go live heap objects, not process memory.
	cpuPct := 100 * (after.CPUSeconds - before.CPUSeconds) / elapsed.Seconds()
	row := []string{*exp, *workload, *pol, *frac, *seed,
		fmt.Sprintf("%.6f", res.HitRatio()), fmt.Sprintf("%.6f", res.ByteHitRatio()),
		fmt.Sprintf("%.3f", res.Percentile(50)), fmt.Sprintf("%.3f", res.Percentile(95)),
		fmt.Sprintf("%.3f", res.Percentile(99)), fmt.Sprintf("%.1f", res.Throughput()),
		fmt.Sprintf("%.1f", cpuPct), fmt.Sprintf("%.1f", float64(after.HeapBytes)/(1<<20)),
		"", "", fmt.Sprintf("mode=%s;requests=%d;hits=%d;errors=%d;deletes=%d;rate=%g;workers=%d;warmup=%g;%s",
			cfg.Mode, res.Requests, res.Hits, res.Errors, res.Deletes, cfg.Rate, cfg.Workers, cfg.Warmup, *notes)}
	fmt.Println(row)
	if *out != "" {
		_, statErr := os.Stat(*out)
		f, err := os.OpenFile(*out, os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0o644)
		if err != nil {
			log.Fatal(err)
		}
		w := csv.NewWriter(f)
		if os.IsNotExist(statErr) {
			_ = w.Write(header)
		}
		_ = w.Write(row)
		w.Flush()
		if err := w.Error(); err != nil {
			log.Fatal(err)
		}
		f.Close()
	}
	if res.Errors > 0 {
		log.Printf("WARNING: %d requests failed", res.Errors)
		os.Exit(2)
	}
}
