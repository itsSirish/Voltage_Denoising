"""One footprint per cell: union footprints that overlap by > 20% of the smaller one (connected components), weights = sum
of the members' weights renormalised. Single change vs the source set, to test whether overlapping trace targets cause the
frame-specific in-cell texture (ROI 7: 3-4 overlapping footprints, worst texture). usage: merge_footprints.py SRC_DIR OUT_DIR"""
import sys, json, numpy as np, tifffile
src, out = sys.argv[1], sys.argv[2]
S = tifffile.imread(src + "/footprints_roistack.tif") > 0; Wt = tifffile.imread(src + "/footprints_weights.tif").astype(np.float32)
n = len(S); parent = list(range(n))
def find(i):
    while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
    return i
for i in range(n):
    for j in range(i + 1, n):
        if (S[i] & S[j]).sum() > 0.2 * min(S[i].sum(), S[j].sum()): parent[find(i)] = find(j)
groups = {}
for i in range(n): groups.setdefault(find(i), []).append(i)
groups = sorted(groups.values())
M = np.stack([S[g].any(0) for g in groups]); W = np.stack([Wt[g].sum(0) * M[k] for k, g in enumerate(groups)])
W /= W.reshape(len(W), -1).sum(1)[:, None, None]
tifffile.imwrite(out + "/footprints_roistack.tif", M.astype(np.uint8)); tifffile.imwrite(out + "/footprints_weights.tif", W.astype(np.float32))
json.dump({"source": src, "groups": groups, "n_in": n, "n_out": len(groups)}, open(out + "/merge.json", "w"), indent=1)
print(n, "->", len(groups), [g for g in groups if len(g) > 1])
