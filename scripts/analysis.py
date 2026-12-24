import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

def load_ltspice_steps(filepath):
    steps = {}
    current_case = None
    rows = []

    with open(filepath, 'r', errors='ignore') as f:
        next(f)
        for line in f:
            s = line.strip()
            if not s:
                continue
            if s.startswith('Step Information:'):
                if current_case is not None and rows:
                    steps[current_case] = pd.DataFrame(rows, columns=['time', 'rx0', 'rx1'])
                m = re.search(r'Case=(\d+)', s, re.IGNORECASE)
                current_case = int(m.group(1)) if m else len(steps)
                rows = []
            else:
                parts = s.split()
                if len(parts) == 3:
                    rows.append((float(parts[0]), float(parts[1]), float(parts[2])))

    if current_case is not None and rows:
        steps[current_case] = pd.DataFrame(rows, columns=['time', 'rx0', 'rx1'])
    return steps

def sample_matrix(df, t_row0=4.5e-3, t_row1=9.5e-3):
    i0 = (df['time'] - t_row0).abs().idxmin()
    i1 = (df['time'] - t_row1).abs().idxmin()
    return np.array([
        [df.loc[i0, 'rx0'], df.loc[i0, 'rx1']],
        [df.loc[i1, 'rx0'], df.loc[i1, 'rx1']]
    ])

def classify_touch(dV, thresh=0.35):
    clean = np.where(dV >= thresh, dV, 0.0)
    active = np.count_nonzero(clean)

    if active == 0:
        return "No Touch", []
    if active == 4 and np.all(clean > 0.8):
        return "Palm / Mistouch", []
    if clean[0, 0] > 0 and clean[1, 1] > 0 and clean[0, 1] == 0 and clean[1, 0] == 0:
        return "2-Finger (0,0) & (1,1)", [(0.0, 0.0), (1.0, 1.0)]
    if clean[0, 1] > 0 and clean[1, 0] > 0 and clean[0, 0] == 0 and clean[1, 1] == 0:
        return "2-Finger (0,1) & (1,0)", [(1.0, 0.0), (0.0, 1.0)]

    y_idx, x_idx = np.indices(clean.shape)
    tot = clean.sum()
    xc = (x_idx * clean).sum() / tot
    yc = (y_idx * clean).sum() / tot
    return f"Centroid ({xc:.2f}, {yc:.2f})", [(xc, yc)]

steps = load_ltspice_steps('Draft2.txt')
V_base = sample_matrix(steps[0])

print(f"{'Case':<6} {'(0,0)':>7} {'(0,1)':>7} {'(1,0)':>7} {'(1,1)':>7}  {'Detection'}")
print("-" * 62)

fig, axes = plt.subplots(2, 3, figsize=(12, 7.5))
for idx, case_id in enumerate(sorted(steps.keys())):
    V = sample_matrix(steps[case_id])
    dV = np.clip(V_base - V, 0, None)
    status, coords = classify_touch(dV)

    print(f"{case_id:<6} {V[0,0]:>7.3f} {V[0,1]:>7.3f} {V[1,0]:>7.3f} {V[1,1]:>7.3f}  {status}")

    ax = axes.flat[idx]
    im = ax.imshow(dV, cmap='inferno', interpolation='bicubic', vmin=0, vmax=2.0, origin='upper')
    for x, y in coords:
        ax.plot(x, y, 'cx', markersize=12, markeredgewidth=2.5)
    ax.set_xticks([0, 1]); ax.set_xticklabels(['RX0', 'RX1'])
    ax.set_yticks([0, 1]); ax.set_yticklabels(['TX0', 'TX1'])
    ax.set_title(f"Case {case_id}: {status}")

fig.colorbar(im, ax=axes.ravel().tolist(), label='Voltage Drop ΔV (V)')
plt.savefig('heatmaps_6cases.png', dpi=200)
plt.show()