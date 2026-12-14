// Package model loads an exported eviction model (blueprint 3.4, Phase 8
// "Export"; Unit 8B) and evaluates it with plain Go code: no cgo, no Python at
// runtime. The file format is written by ml/export.py, which documents every
// field; this package mirrors its scoring rules:
//
//	lr:   z = [t(x_0..x_11), 1{x_j == MISSING} for j in missing_indicator_features],
//	      t(x) = ln(1 + x) if x >= 0 else 0; score = z . weights + bias
//	gbdt: walk each tree from its root, going left if x[feature] <= threshold
//	      (a NaN input follows default_left where nan_split is true) until a
//	      leaf; raw = sum of leaf values; score = -raw if negate else raw
//
// A higher score means "keep". Load refuses a file whose format, type or
// feature list does not match (blueprint 3.4: "The Go loader must refuse a
// file whose feature list does not match"). The file's version string is kept
// for reporting; it is a hash of Python's JSON text and is not recomputed here.
package model

import (
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"os"
	"slices"
)

// Format is the only model file format this package reads.
const Format = "adaptive-cache-model/1"

// FeatureNames is the Go feature list, in input order. It must equal
// ml.features.FEATURE_NAMES; Load refuses a model trained on another list.
var FeatureNames = []string{"since_last", "count_w1", "count_w5", "count_w15", "gap1", "gap2",
	"gap3", "gap_mean", "size", "age", "miss_cost", "last_prefetch"}

// File is the JSON layout written by ml/export.py (fields used in Go).
type File struct {
	Format       string   `json:"format"`
	Type         string   `json:"type"`
	Label        string   `json:"label"`
	Config       string   `json:"config"`
	FeatureNames []string `json:"feature_names"`
	Missing      float64  `json:"missing_value"`
	K            int      `json:"K"`
	WindowW      int64    `json:"window_W"`
	SwitchAt     int64    `json:"switch_at"`
	Version      string   `json:"version"`
	LR           *struct {
		Weights  []float64 `json:"weights"`
		Bias     float64   `json:"bias"`
		MissCols []int     `json:"missing_indicator_features"`
	} `json:"lr"`
	Trees *struct {
		Feature     []int     `json:"feature"`
		Threshold   []float64 `json:"threshold"`
		Left        []int     `json:"left"`
		Right       []int     `json:"right"`
		Value       []float64 `json:"value"`
		Leaf        []bool    `json:"leaf"`
		DefaultLeft []bool    `json:"default_left"`
		NaNSplit    []bool    `json:"nan_split"`
		Roots       []int     `json:"roots"`
		Negate      bool      `json:"negate"`
	} `json:"trees"`
}

// Model is a loaded, checked model.
type Model struct {
	File
	nf int
}

// ErrBadModel wraps every reason a model file is refused.
var ErrBadModel = errors.New("model: bad model file")

// Load reads path and checks it against the caller's feature list.
func Load(path string, features []string) (*Model, error) {
	b, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	return Parse(b, features)
}

// Parse checks and builds a model from the JSON contents of a model file.
func Parse(b []byte, features []string) (*Model, error) {
	var f File
	if err := json.Unmarshal(b, &f); err != nil {
		return nil, fmt.Errorf("%w: %v", ErrBadModel, err)
	}
	bad := func(format string, a ...any) error {
		return fmt.Errorf("%w: "+format, append([]any{ErrBadModel}, a...)...)
	}
	if f.Format != Format {
		return nil, bad("format %q, want %q", f.Format, Format)
	}
	if !slices.Equal(f.FeatureNames, features) {
		return nil, bad("feature list %v does not match %v", f.FeatureNames, features)
	}
	nf := len(features)
	switch f.Type {
	case "lr":
		if f.LR == nil || len(f.LR.Weights) != nf+len(f.LR.MissCols) {
			return nil, bad("lr weights do not match the inputs")
		}
		for _, j := range f.LR.MissCols {
			if j < 0 || j >= nf {
				return nil, bad("missing indicator feature %d out of range", j)
			}
		}
	case "gbdt":
		t := f.Trees
		if t == nil {
			return nil, bad("gbdt file has no trees")
		}
		n := len(t.Feature)
		if len(t.Threshold) != n || len(t.Left) != n || len(t.Right) != n || len(t.Value) != n ||
			len(t.Leaf) != n || len(t.DefaultLeft) != n || len(t.NaNSplit) != n {
			return nil, bad("tree arrays have different lengths")
		}
		for i := 0; i < n; i++ {
			if t.Leaf[i] {
				continue
			}
			// children must come later, so every walk ends (ml/trees.py builds them so)
			if t.Feature[i] < 0 || t.Feature[i] >= nf || t.Left[i] <= i || t.Right[i] <= i || t.Left[i] >= n || t.Right[i] >= n {
				return nil, bad("tree node %d is malformed", i)
			}
		}
		for _, r := range t.Roots {
			if r < 0 || r >= n {
				return nil, bad("tree root %d out of range", r)
			}
		}
	default:
		return nil, bad("unknown model type %q", f.Type)
	}
	return &Model{File: f, nf: nf}, nil
}

// Score returns the keep score of one feature row (len(x) == number of features).
func (m *Model) Score(x []float64) float64 {
	if m.Type == "lr" {
		w := m.LR.Weights
		s := 0.0
		for i, v := range x[:m.nf] {
			if v >= 0 {
				s += math.Log1p(v) * w[i]
			}
		}
		for k, j := range m.LR.MissCols {
			if x[j] == m.Missing {
				s += w[m.nf+k]
			}
		}
		return s + m.LR.Bias
	}
	t := m.Trees
	raw := 0.0
	for _, i := range t.Roots {
		for !t.Leaf[i] {
			v := x[t.Feature[i]]
			left := v <= t.Threshold[i]
			if math.IsNaN(v) && t.NaNSplit[i] {
				left = t.DefaultLeft[i]
			}
			if left {
				i = t.Left[i]
			} else {
				i = t.Right[i]
			}
		}
		raw += t.Value[i]
	}
	if t.Negate {
		return -raw
	}
	return raw
}
