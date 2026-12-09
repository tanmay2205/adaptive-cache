package backend

import (
	"bytes"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func TestClassIsStableAndSpread(t *testing.T) {
	b := New(Options{})
	count := make([]int, 3)
	for i := 0; i < 3000; i++ {
		k := "key" + strings.Repeat("x", i%7) + string(rune('a'+i%26)) + string(rune('0'+i%10)) + string(rune(i))
		c := b.Class(k)
		if c != b.Class(k) {
			t.Fatal("class not stable")
		}
		count[c]++
	}
	for c, n := range count {
		if n < 700 {
			t.Errorf("class %d has %d of 3000 keys", c, n)
		}
	}
}

func TestDelayAndJitter(t *testing.T) {
	b := New(Options{Delays: []time.Duration{100 * time.Millisecond}, Jitter: 0.1})
	for i := 0; i < 1000; i++ {
		if d := b.Delay("k"); d < 90*time.Millisecond || d > 110*time.Millisecond {
			t.Fatalf("delay %v outside +-10%%", d)
		}
	}
	if d := New(Options{Delays: []time.Duration{0}}).Delay("k"); d != 0 {
		t.Fatalf("zero class delay %v", d)
	}
}

func TestHandlerServesValueAndCounts(t *testing.T) {
	var slept []time.Duration
	b := New(Options{Delays: []time.Duration{7 * time.Millisecond},
		Sleep: func(d time.Duration) { slept = append(slept, d) }})
	srv := httptest.NewServer(b.Handler())
	defer srv.Close()
	get := func(q string) (int, []byte) {
		r, err := http.Get(srv.URL + q)
		if err != nil {
			t.Fatal(err)
		}
		defer r.Body.Close()
		body, _ := io.ReadAll(r.Body)
		return r.StatusCode, body
	}
	if c, v := get("/v1/obj?key=a&size=37"); c != 200 || !bytes.Equal(v, Value("a", 37)) {
		t.Fatalf("status %d body %q", c, v)
	}
	if _, v := get("/v1/obj?key=a"); len(v) != 100 {
		t.Fatalf("default size %d", len(v))
	}
	if c, _ := get("/v1/obj"); c != 400 {
		t.Fatalf("missing key gave %d", c)
	}
	if c, _ := get("/v1/obj?key=a&size=-1"); c != 400 {
		t.Fatalf("bad size gave %d", c)
	}
	if b.Calls() != 2 || len(slept) != 2 || slept[0] != 7*time.Millisecond {
		t.Fatalf("calls %d slept %v", b.Calls(), slept)
	}
	if _, s := get("/stats"); !strings.Contains(string(s), `"calls":2`) {
		t.Fatalf("stats %s", s)
	}
}

func TestValueDeterministic(t *testing.T) {
	if !bytes.Equal(Value("k", 50), Value("k", 50)) || bytes.Equal(Value("k", 50), Value("j", 50)) {
		t.Fatal("Value not deterministic per key")
	}
}
