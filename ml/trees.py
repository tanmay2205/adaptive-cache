"""Fast evaluation of a trained LightGBM forest for the simulator (Unit 8A).

LightGBM's own predict costs about 1 ms per call of 64 rows here, and the
learned policy calls it at every eviction (about a million per run), so the
trees are compiled into flat numpy arrays and all trees are walked at once,
one level per step. Numerical splits only ("<=", as LightGBM does). The test
requires equality with LightGBM's raw score within 1e-9.

The raw score is monotone in the predicted probability (binary) and equal to
the prediction (regression), so the policy can rank candidates by it.
"""
from __future__ import annotations

import numpy as np


class CompiledForest:
    def __init__(self, feat, thr, left, right, value, leaf, roots, default_left, nan_split):
        self.feat, self.thr, self.left, self.right = feat, thr, left, right
        self.value, self.leaf, self.roots = value, leaf, roots
        self.default_left, self.nan_split = default_left, nan_split
        # depth = longest root-to-leaf path (number of steps raw() takes)
        depth = np.zeros(len(feat), dtype=np.int64)
        for i in range(len(feat) - 1, -1, -1):        # children have larger indices
            if not leaf[i]:
                depth[i] = 1 + max(depth[left[i]], depth[right[i]])
        self.depth = int(depth[roots].max()) if len(roots) else 0

    @classmethod
    def from_booster(cls, booster) -> "CompiledForest":
        feat, thr, left, right, value, leaf, dleft, nan_split, roots = ([] for _ in range(9))

        def add(node) -> int:
            i = len(feat)
            for lst, v in ((feat, 0), (thr, 0.0), (left, i), (right, i), (value, 0.0),
                           (leaf, True), (dleft, True), (nan_split, False)):
                lst.append(v)
            if "leaf_value" in node:
                value[i] = node["leaf_value"]
                return i
            if node.get("decision_type", "<=") != "<=":
                raise ValueError(f"unsupported split {node.get('decision_type')}")
            leaf[i] = False
            feat[i] = node["split_feature"]
            thr[i] = node["threshold"]
            dleft[i] = bool(node.get("default_left", True))
            nan_split[i] = node.get("missing_type", "None") == "NaN"
            left[i] = add(node["left_child"])
            right[i] = add(node["right_child"])
            return i

        for tree in booster.dump_model()["tree_info"]:
            roots.append(add(tree["tree_structure"]))
        a = np.asarray
        return cls(a(feat, dtype=np.int64), a(thr, dtype=float), a(left, dtype=np.int64),
                   a(right, dtype=np.int64), a(value, dtype=float), a(leaf, dtype=bool),
                   a(roots, dtype=np.int64), a(dleft, dtype=bool), a(nan_split, dtype=bool))

    def raw(self, X: np.ndarray) -> np.ndarray:
        """Sum of leaf values per row. Leaves point to themselves, so every row
        and tree takes the same number of steps (the forest's depth)."""
        X = np.ascontiguousarray(X, dtype=float)
        n, nf = X.shape
        T = len(self.roots)
        idx = np.tile(self.roots, n)
        base = np.repeat(np.arange(n) * nf, T)
        flat = X.ravel()
        check_nan = bool(self.nan_split.any()) and bool(np.isnan(flat).any())
        for _ in range(self.depth):
            x = flat.take(base + self.feat.take(idx))
            go_left = x <= self.thr.take(idx)
            if check_nan:
                nan = np.isnan(x) & self.nan_split.take(idx)
                go_left = np.where(nan, self.default_left.take(idx), go_left)
            idx = np.where(go_left, self.left.take(idx), self.right.take(idx))
        return self.value.take(idx).reshape(n, T).sum(axis=1)
