// Package telemetry is the node's non-blocking event logger (blueprint
// Phase 7). A request hands its event to Log, which never waits: if the
// buffer is full the event is dropped and counted. One writer goroutine
// turns events into CSV rows in the format of blueprint 3.4:
//
//	ts_ms,node_id,session_id,key,op,hit,latency_us,size,policy_name,prefetched
//
// Every logged event ends up in exactly one of Written or Dropped.
package telemetry

import (
	"bufio"
	"encoding/csv"
	"io"
	"runtime"
	"strconv"
	"sync/atomic"
)

// Header is the telemetry CSV header (blueprint 3.4).
var Header = []string{"ts_ms", "node_id", "session_id", "key", "op", "hit",
	"latency_us", "size", "policy_name", "prefetched"}

// Event is one request as seen by a node.
type Event struct {
	TsMs       int64 // wall-clock milliseconds when the request arrived
	Node       string
	Session    string
	Key        string
	Op         string // GET, SET or DELETE
	Hit        bool
	LatencyUs  int64
	Size       int64
	Policy     string
	Prefetched bool
}

// Logger writes events in the background. Create with New, stop with Close.
type Logger struct {
	ch       chan Event
	done     chan struct{}
	closed   atomic.Bool
	inflight atomic.Int64 // Log calls between their closed check and their send
	written  atomic.Int64
	dropped  atomic.Int64
	err      error // first write error; read after done
}

// New starts a logger writing to w with a buffer of buf events.
func New(w io.Writer, buf int) *Logger {
	if buf < 1 {
		buf = 1
	}
	l := &Logger{ch: make(chan Event, buf), done: make(chan struct{})}
	go l.run(w)
	return l
}

// Log queues e without blocking. It returns false, and counts a drop, when
// the buffer is full or the logger is closed.
func (l *Logger) Log(e Event) bool {
	l.inflight.Add(1)
	defer l.inflight.Add(-1)
	if l.closed.Load() {
		l.dropped.Add(1)
		return false
	}
	select {
	case l.ch <- e:
		return true
	default:
		l.dropped.Add(1)
		return false
	}
}

// Written is the number of events written so far; Dropped the number dropped.
func (l *Logger) Written() int64 { return l.written.Load() }
func (l *Logger) Dropped() int64 { return l.dropped.Load() }

// Close stops accepting events, writes the ones already queued, flushes and
// returns the first write error. Later Log calls count as drops.
func (l *Logger) Close() error {
	if l.closed.Swap(true) {
		<-l.done
		return l.err
	}
	for l.inflight.Load() != 0 { // a Log that passed the closed check may still send
		runtime.Gosched()
	}
	close(l.ch)
	<-l.done
	return l.err
}

func (l *Logger) run(w io.Writer) {
	defer close(l.done)
	bw := bufio.NewWriterSize(w, 64<<10)
	cw := csv.NewWriter(bw)
	keep := func(err error) {
		if l.err == nil && err != nil {
			l.err = err
		}
	}
	keep(cw.Write(Header))
	row := make([]string, len(Header))
	for e := range l.ch {
		row[0] = strconv.FormatInt(e.TsMs, 10)
		row[1], row[2], row[3], row[4] = e.Node, e.Session, e.Key, e.Op
		row[5] = bit(e.Hit)
		row[6] = strconv.FormatInt(e.LatencyUs, 10)
		row[7] = strconv.FormatInt(e.Size, 10)
		row[8], row[9] = e.Policy, bit(e.Prefetched)
		keep(cw.Write(row))
		l.written.Add(1)
		if len(l.ch) == 0 { // idle: push rows out so a reader sees them
			cw.Flush()
			keep(cw.Error())
			keep(bw.Flush())
		}
	}
	cw.Flush()
	keep(cw.Error())
	keep(bw.Flush())
}

func bit(b bool) string {
	if b {
		return "1"
	}
	return "0"
}
