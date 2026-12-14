package model

import (
	"compress/gzip"
	"encoding/csv"
	"errors"
	"math"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"testing"
)

// modelsDir holds the frozen model files (ml/export.py, D-116).
var modelsDir = filepath.Join("..", "..", "..", "results", "unit8b", "models")

// tol is the allowed difference between Go and Python scores, relative to
// max(1, |python score|). Both evaluate the same float64 parameters; only the
// order of additions differs (numpy's dot and sum versus a Go loop).
const tol = 1e-9

func readRows(t *testing.T, path string) ([][]float64, []float64) {
	t.Helper()
	f, err := os.Open(path)
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	gz, err := gzip.NewReader(f)
	if err != nil {
		t.Fatal(err)
	}
	recs, err := csv.NewReader(gz).ReadAll()
	if err != nil {
		t.Fatal(err)
	}
	if strings.Join(recs[0], ",") != strings.Join(FeatureNames, ",")+",score" {
		t.Fatalf("%s: header %v", path, recs[0])
	}
	var X [][]float64
	var y []float64
	for _, r := range recs[1:] {
		row := make([]float64, len(r))
		for i, s := range r {
			if row[i], err = strconv.ParseFloat(s, 64); err != nil {
				t.Fatal(err)
			}
		}
		X, y = append(X, row[:len(FeatureNames)]), append(y, row[len(FeatureNames)])
	}
	return X, y
}

// TestEqualityWithPython is the blueprint Phase 8 export test: on 10,000
// sample rows per model (plus 200 threshold-edge rows for trees) the Go score
// equals the Python score. Rows: python -m ml.equality_rows.
func TestEqualityWithPython(t *testing.T) {
	files, _ := filepath.Glob(filepath.Join("testdata", "equality", "*.csv.gz"))
	if len(files) != 18 {
		t.Fatalf("want 18 equality files, found %d", len(files))
	}
	for _, p := range files {
		name := strings.TrimSuffix(filepath.Base(p), ".csv.gz")
		m, err := Load(filepath.Join(modelsDir, name+".json"), FeatureNames)
		if err != nil {
			t.Fatalf("%s: %v", name, err)
		}
		X, y := readRows(t, p)
		if len(X) < 10000 {
			t.Fatalf("%s: only %d rows", name, len(X))
		}
		worst := 0.0
		for i, x := range X {
			d := math.Abs(m.Score(x)-y[i]) / math.Max(1, math.Abs(y[i]))
			worst = math.Max(worst, d)
			if d > tol {
				t.Fatalf("%s row %d: go %.17g python %.17g", name, i, m.Score(x), y[i])
			}
		}
		t.Logf("%s (%s, version %s): %d rows, max relative difference %.3g", name, m.Type, m.Version, len(X), worst)
	}
}

const lrFile = `{"format":"adaptive-cache-model/1","type":"lr","feature_names":%s,"missing_value":-1.0,
"lr":{"weights":[1,0,0,0,0,0,0,0,0,0,0,2, 10],"bias":0.5,"missing_indicator_features":[4]}}`

func names(list []string) string {
	q := make([]string, len(list))
	for i, s := range list {
		q[i] = strconv.Quote(s)
	}
	return "[" + strings.Join(q, ",") + "]"
}

func TestLRByHand(t *testing.T) {
	m, err := Parse([]byte(strings.Replace(lrFile, "%s", names(FeatureNames), 1)), FeatureNames)
	if err != nil {
		t.Fatal(err)
	}
	x := make([]float64, 12)
	x[0], x[4], x[11] = math.E-1, -1, 1 // ln(e) * 1 + ln(2) * 2 + missing gap1 * 10 + 0.5
	if got, want := m.Score(x), 1+2*math.Ln2+10+0.5; math.Abs(got-want) > 1e-12 {
		t.Fatalf("score %v, want %v", got, want)
	}
}

func TestTreeByHandIncludingEdgesAndNaN(t *testing.T) {
	// one tree: x[3] <= 2 (NaN goes right) -> leaf 1.5, else leaf -4; negated
	f := `{"format":"adaptive-cache-model/1","type":"gbdt","feature_names":` + names(FeatureNames) + `,
"trees":{"feature":[3,0,0],"threshold":[2,0,0],"left":[1,1,2],"right":[2,1,2],"value":[0,1.5,-4],
"leaf":[false,true,true],"default_left":[false,true,true],"nan_split":[true,false,false],"roots":[0],"negate":true}}`
	m, err := Parse([]byte(f), FeatureNames)
	if err != nil {
		t.Fatal(err)
	}
	x := make([]float64, 12)
	for _, c := range []struct{ v, want float64 }{{2, -1.5}, {1.9, -1.5}, {2.0000001, 4}, {math.NaN(), 4}} {
		x[3] = c.v
		if got := m.Score(x); got != c.want {
			t.Fatalf("x3=%v: score %v, want %v", c.v, got, c.want)
		}
	}
}

func TestRefusesBadFiles(t *testing.T) {
	good := strings.Replace(lrFile, "%s", names(FeatureNames), 1)
	swapped := append([]string{FeatureNames[1], FeatureNames[0]}, FeatureNames[2:]...)
	cases := map[string]string{
		"feature list": strings.Replace(lrFile, "%s", names(swapped), 1),
		"format":       strings.Replace(good, "adaptive-cache-model/1", "other/1", 1),
		"type":         strings.Replace(good, `"type":"lr"`, `"type":"svm"`, 1),
		"weights":      strings.Replace(good, "2, 10]", "2]", 1),
		"tree": `{"format":"adaptive-cache-model/1","type":"gbdt","feature_names":` + names(FeatureNames) + `,
"trees":{"feature":[0],"threshold":[1],"left":[0],"right":[0],"value":[0],"leaf":[false],"default_left":[true],"nan_split":[false],"roots":[0],"negate":false}}`,
	}
	for what, f := range cases {
		if _, err := Parse([]byte(f), FeatureNames); !errors.Is(err, ErrBadModel) {
			t.Errorf("%s: want ErrBadModel, got %v", what, err)
		}
	}
	// the Go list must also equal the list the file was trained on
	if _, err := Parse([]byte(good), swapped); !errors.Is(err, ErrBadModel) {
		t.Errorf("caller list differs: want ErrBadModel, got %v", err)
	}
}
