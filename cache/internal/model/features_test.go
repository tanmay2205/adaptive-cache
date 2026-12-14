package model

import (
	"bufio"
	"compress/gzip"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"testing"
)

// TestFeatureParityWithPython replays the scripts written by
// `python -m ml.feature_parity_rows` and requires every feature row to equal
// the Python value exactly (all features are integers, or a ratio of two
// integers computed the same way, or a copied trace value).
func TestFeatureParityWithPython(t *testing.T) {
	files, _ := filepath.Glob(filepath.Join("testdata", "features", "*.csv.gz"))
	if len(files) != 2 {
		t.Fatalf("want 2 parity files, found %d", len(files))
	}
	for _, p := range files {
		fh, err := os.Open(p)
		if err != nil {
			t.Fatal(err)
		}
		gz, err := gzip.NewReader(fh)
		if err != nil {
			t.Fatal(err)
		}
		sc := bufio.NewScanner(gz)
		var f *Features
		got := make([]float64, len(FeatureNames))
		rows, reqs := 0, 0
		for sc.Scan() {
			r := strings.Split(sc.Text(), ",")
			num := func(i int) float64 {
				v, err := strconv.ParseFloat(r[i], 64)
				if err != nil {
					t.Fatal(err)
				}
				return v
			}
			switch r[0] {
			case "W":
				f = NewFeatures(int64(num(1)))
			case "R":
				reqs++
				if r[3] == "DELETE" {
					f.Delete(r[2], int64(num(1)))
				} else {
					f.Access(r[2], int64(num(4)), num(5), int64(num(1)))
				}
			case "Q":
				rows++
				f.Row(r[2], int64(num(1)), got)
				for i := range got {
					if want := num(3 + i); got[i] != want {
						t.Fatalf("%s t=%s key %s: %s = %v, python %v", filepath.Base(p), r[1], r[2], FeatureNames[i], got[i], want)
					}
				}
			}
		}
		fh.Close()
		t.Logf("%s: %d requests, %d feature rows equal", filepath.Base(p), reqs, rows)
	}
}

// Shards see non-consecutive request indices (D-116); that must not change
// the features, only the order rule.
func TestFeaturesWithGapsInTime(t *testing.T) {
	f := NewFeatures(10)
	for _, i := range []int64{3, 7, 20, 41} {
		f.Access("a", 5, 1, i)
	}
	got := make([]float64, 12)
	f.Row("a", 50, got)
	want := []float64{9, 1, 4, 4, 21, 13, 4, 38.0 / 3, 5, 47, 1, 0}
	for i := range want {
		if got[i] != want[i] {
			t.Fatalf("%s = %v, want %v", FeatureNames[i], got[i], want[i])
		}
	}
	defer func() {
		if recover() == nil {
			t.Fatal("an access out of order must panic")
		}
	}()
	f.Access("b", 1, 1, 41)
}
