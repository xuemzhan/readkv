"""
audit3 draft tables generator.
Reads scores_tidy.jsonl and runs_summary.csv, produces T1-T4 CSV+Markdown + README.
"""
import json, csv, os, re
from collections import defaultdict

# Paths
JSONL = 'reports/data/gpu_experiments/audit3_v1/processed/scores_tidy.jsonl'
SUMMARY = 'reports/data/gpu_experiments/audit3_v1/processed/runs_summary.csv'
OUTDIR = 'reports/figures/audit3_draft/tables'
os.makedirs(OUTDIR, exist_ok=True)

# Load all records
records = []
with open(JSONL) as f:
    for line in f:
        records.append(json.loads(line))

# Load runs summary
runs_info = {}
with open(SUMMARY) as f:
    reader = csv.DictReader(f)
    for row in reader:
        runs_info[row['run_id']] = row

# Helper: must_flip derived from correct_A != correct_B
def must_flip(r):
    return r['correct_A'] != r['correct_B']

# Helper: compute dual rate for a list of records
def dual_rate_all(recs):
    """口径 a: all records"""
    if not recs:
        return None, 0
    dc = sum(1 for r in recs if r['dual_correct'])
    return dc / len(recs), len(recs)

def dual_rate_excl_mf_false(recs):
    """口径 b: exclude must_flip=False"""
    mf = [r for r in recs if must_flip(r)]
    if not mf:
        return None, 0
    dc = sum(1 for r in mf if r['dual_correct'])
    return dc / len(mf), len(mf)

# Helper: compute metrics for a run_id + arm
def compute_arm_metrics(run_id, arm):
    recs = [r for r in records if r['run_id'] == run_id and r['arm'] == arm]
    if not recs:
        return None
    da, na = dual_rate_all(recs)
    db, nb = dual_rate_excl_mf_false(recs)
    ecf_vals = [abs(r['E_CF']) for r in recs]
    max_ecf = max(ecf_vals) if ecf_vals else None
    mean_ecf = sum(ecf_vals)/len(ecf_vals) if ecf_vals else None
    return {
        'dual_a': da, 'n_a': na,
        'dual_b': db, 'n_b': nb,
        'max_abs_E_CF': max_ecf,
        'mean_abs_E_CF': mean_ecf,
        'n_recs': len(recs),
    }

# Helper: L (lift) = Joint_dual - Self_dual
def compute_lift(run_id):
    self_m = compute_arm_metrics(run_id, 'self')
    joint_m = compute_arm_metrics(run_id, 'joint')
    if self_m is None or joint_m is None:
        return None, None, None
    # L based on口径 a
    L_a = (joint_m['dual_a'] - self_m['dual_a']) if (joint_m['dual_a'] is not None and self_m['dual_a'] is not None) else None
    # L based on口径 b
    L_b = (joint_m['dual_b'] - self_m['dual_b']) if (joint_m['dual_b'] is not None and self_m['dual_b'] is not None) else None
    return L_a, L_b, self_m

# Format helpers
def fmt_pct(v, digits=4):
    if v is None:
        return 'NA'
    return f"{v:.{digits}f}"

def fmt_ecf(v):
    if v is None:
        return 'NA'
    return f"{v:.5f}"

# ========== T1: E1 (C1/C2/C3) ==========
# C1: audit3_C1_s0 (seed 0)
# C2: audit3_C2_p{0,1,2}_s0 (seed 0, 3 perms)
# C3: audit3_C3_p{0,1,2}_s0 (seed 0, 3 perms)

t1_cells = [
    ('C1', 'audit3_C1_s0'),
    ('C2_p0', 'audit3_C2_p0_s0'),
    ('C2_p1', 'audit3_C2_p1_s0'),
    ('C2_p2', 'audit3_C2_p2_s0'),
    ('C3_p0', 'audit3_C3_p0_s0'),
    ('C3_p1', 'audit3_C3_p1_s0'),
    ('C3_p2', 'audit3_C3_p2_s0'),
]

t1_rows = []
for cell_name, run_id in t1_cells:
    seed = 0  # all E1 are seed 0
    self_m = compute_arm_metrics(run_id, 'self')
    joint_m = compute_arm_metrics(run_id, 'joint')
    row = {
        'cell': cell_name,
        'seed': seed,
        'run_id': run_id,
        'Joint_dual_a': fmt_pct(joint_m['dual_a']) if joint_m else 'NA',
        'Joint_dual_b': fmt_pct(joint_m['dual_b']) if joint_m else 'NA',
        'Self_dual_a': fmt_pct(self_m['dual_a']) if self_m else 'NA',
        'Self_dual_b': fmt_pct(self_m['dual_b']) if self_m else 'NA',
        'R2': 'NA (not in jsonl)',
        'max_abs_E_CF': fmt_ecf(joint_m['max_abs_E_CF']) if joint_m else 'NA',
    }
    t1_rows.append(row)

# Write T1
with open(os.path.join(OUTDIR, 'T1_E1.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['cell', 'seed', 'run_id', 'Joint_dual_a', 'Joint_dual_b', 'Self_dual_a', 'Self_dual_b', 'R2', 'max_abs_E_CF'])
    w.writeheader()
    w.writerows(t1_rows)

# ========== T2: E2 (M0-M6) ==========
# M0: audit3_M0_s{0,1,2} (affine, λ=1e-3)
# M1: audit3_M1_s{0,1,2} (linear_fw, λ=cv=1.0)
# M2: audit3_M2_s{0,1,2} (ridge_per_head, λ=cv=1.0)
# M3: audit3_M3_lam{1e-5,1e-4,1e-3→missing,1e-2,1e-1,1}_s{0,1,2}
# M4: audit3_M4_n{30,60}_s{0,1,2} + M0 for n=120
# M5: audit3_M5_s{0,1,2} (shuffled_target)
# M6: audit3_M6_s{0,1,2} (layer_perm)

# Note: M3 λ=1e-3 has no dedicated runs (M0 is the same config but from a different source)
# Per G6 issue 3: "M3 λ=1e-3 缺格" - the unified table has null for λ=1e-3

m_configs = [
    # (cell_name, run_id_pattern, λ_str, n_note)
    ('M0', [f'audit3_M0_s{s}' for s in range(3)], '1e-3', 'n_train=120'),
    ('M1', [f'audit3_M1_s{s}' for s in range(3)], 'cv→1.0', 'n_train=120'),
    ('M2', [f'audit3_M2_s{s}' for s in range(3)], 'cv→1.0', 'n_train=120'),
    ('M3_1e-5', [f'audit3_M3_lam1e-5_s{s}' for s in range(3)], '1e-5', 'n_train=120'),
    ('M3_1e-4', [f'audit3_M3_lam1e-4_s{s}' for s in range(3)], '1e-4', 'n_train=120'),
    ('M3_1e-3', [], '1e-3', 'NULL (缺格; M0 属另一来源)'),
    ('M3_1e-2', [f'audit3_M3_lam1e-2_s{s}' for s in range(3)], '1e-2', 'n_train=120'),
    ('M3_1e-1', [f'audit3_M3_lam1e-1_s{s}' for s in range(3)], '1e-1', 'n_train=120'),
    ('M3_1', [f'audit3_M3_lam1_s{s}' for s in range(3)], '1', 'n_train=120'),
    ('M4_n30', [f'audit3_M4_n30_s{s}' for s in range(3)], '1e-3', 'n_train=30'),
    ('M4_n60', [f'audit3_M4_n60_s{s}' for s in range(3)], '1e-3', 'n_train=60'),
    ('M4_n120', [f'audit3_M0_s{s}' for s in range(3)], '1e-3', 'n_train=120 (复用M0)'),
    ('M5', [f'audit3_M5_s{s}' for s in range(3)], '1e-3', 'shuffled_target'),
    ('M6', [f'audit3_M6_s{s}' for s in range(3)], '1e-3', 'layer_perm'),
]

t2_rows = []
for cell_name, run_ids, lam_str, n_note in m_configs:
    for seed_idx, run_id in enumerate(run_ids):
        seed = seed_idx  # s0=0, s1=1, s2=2
        self_m = compute_arm_metrics(run_id, 'self')
        joint_m = compute_arm_metrics(run_id, 'joint')
        # Paper convention: L is Self minus Joint in percentage points.
        row = {
            'cell': cell_name,
            'seed': seed,
            'run_id': run_id,
            'lambda': lam_str,
            'n_note': n_note,
            'Joint_dual_a': fmt_pct(joint_m['dual_a']) if joint_m else 'NA',
            'Joint_dual_b': fmt_pct(joint_m['dual_b']) if joint_m else 'NA',
            'Self_dual_a': fmt_pct(self_m['dual_a']) if self_m else 'NA',
            'Self_dual_b': fmt_pct(self_m['dual_b']) if self_m else 'NA',
            'L_a_pp': fmt_pct(100 * (self_m['dual_a'] - joint_m['dual_a']), 2)
                       if self_m and joint_m and None not in (self_m['dual_a'], joint_m['dual_a']) else 'NA',
            'L_b_pp': fmt_pct(100 * (self_m['dual_b'] - joint_m['dual_b']), 2)
                       if self_m and joint_m and None not in (self_m['dual_b'], joint_m['dual_b']) else 'NA',
            'mean_abs_E_CF': fmt_ecf(joint_m['mean_abs_E_CF']) if joint_m else 'NA',
            'max_abs_E_CF': fmt_ecf(joint_m['max_abs_E_CF']) if joint_m else 'NA',
        }
        t2_rows.append(row)
    if not run_ids:
        # NULL cell (M3 λ=1e-3)
        for seed in range(3):
            row = {
                'cell': cell_name,
                'seed': seed,
                'run_id': 'NULL',
                'lambda': lam_str,
                'n_note': n_note,
                'Joint_dual_a': 'NA',
                'Joint_dual_b': 'NA',
                'Self_dual_a': 'NA',
                'Self_dual_b': 'NA',
                'L_a_pp': 'NA',
                'L_b_pp': 'NA',
                'mean_abs_E_CF': 'NA',
                'max_abs_E_CF': 'NA',
            }
            t2_rows.append(row)

# Write T2
with open(os.path.join(OUTDIR, 'T2_E2.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['cell', 'seed', 'run_id', 'lambda', 'n_note', 'Joint_dual_a', 'Joint_dual_b', 'Self_dual_a', 'Self_dual_b', 'L_a_pp', 'L_b_pp', 'mean_abs_E_CF', 'max_abs_E_CF'])
    w.writeheader()
    w.writerows(t2_rows)

# ========== T3: E5 (V0-V4) ==========
# V0: legacyall (s0,s1,s2)
# V1: dropq (s0,s1,s2) - s2 has sample_insufficient
# V2: dropd (s0,s1,s2)
# V3: drop_entity - no runs (null)
# V4: drop_all - no runs (null)

v_configs = [
    ('V0_legacyall', [f'audit3_E5_legacyall_s{s}' for s in range(3)]),
    ('V1_dropq', [f'audit3_E5_dropq_s{s}' for s in range(3)]),
    ('V2_dropd', [f'audit3_E5_dropd_s{s}' for s in range(3)]),
    ('V3_drop_entity', []),
    ('V4_drop_all', []),
]

t3_rows = []
for cell_name, run_ids in v_configs:
    if not run_ids:
        for seed in range(3):
            row = {
                'cell': cell_name,
                'seed': seed,
                'run_id': 'NULL',
                'Joint_dual_a': 'NA',
                'Joint_dual_b': 'NA',
                'Self_dual_a': 'NA',
                'Self_dual_b': 'NA',
                'L_a': 'NA',
                'L_b': 'NA',
                'n_eval': 'NA',
                'sample_insufficient': 'YES (V3/V4 无产物)',
                'note': '训练对=0，无法拟合',
            }
            t3_rows.append(row)
        continue
    for seed_idx, run_id in enumerate(run_ids):
        seed = seed_idx
        self_m = compute_arm_metrics(run_id, 'self')
        joint_m = compute_arm_metrics(run_id, 'joint')
        L_a, L_b, _ = compute_lift(run_id)
        
        # Check for sample_insufficient in note
        note_str = runs_info.get(run_id, {}).get('note', '') if run_id in runs_info else ''
        # Also check the records
        sample_rec = [r for r in records if r['run_id'] == run_id]
        note_from_rec = sample_rec[0].get('note', '') if sample_rec else ''
        is_insufficient = 'sample_insufficient' in note_from_rec or 'sample_insufficient' in note_str
        
        # n_eval = number of evaluable records in joint arm
        joint_recs = [r for r in records if r['run_id'] == run_id and r['arm'] == 'joint']
        n_eval = sum(1 for r in joint_recs if r['evaluable'])
        insufficient_flag = 'YES (<30)' if n_eval < 30 else ''
        
        row = {
            'cell': cell_name,
            'seed': seed,
            'run_id': run_id,
            'Joint_dual_a': fmt_pct(joint_m['dual_a']) if joint_m else 'NA',
            'Joint_dual_b': fmt_pct(joint_m['dual_b']) if joint_m else 'NA',
            'Self_dual_a': fmt_pct(self_m['dual_a']) if self_m else 'NA',
            'Self_dual_b': fmt_pct(self_m['dual_b']) if self_m else 'NA',
            'L_a': fmt_pct(L_a) if L_a is not None else 'NA',
            'L_b': fmt_pct(L_b) if L_b is not None else 'NA',
            'n_eval': n_eval,
            'sample_insufficient': insufficient_flag,
            'note': note_from_rec if is_insufficient else '',
        }
        t3_rows.append(row)

# Write T3
with open(os.path.join(OUTDIR, 'T3_E5.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['cell', 'seed', 'run_id', 'Joint_dual_a', 'Joint_dual_b', 'Self_dual_a', 'Self_dual_b', 'L_a', 'L_b', 'n_eval', 'sample_insufficient', 'note'])
    w.writeheader()
    w.writerows(t3_rows)

# ========== T4: K1 ==========
# K1: audit3_K1_s{0,1,2}
# Two口径 for self inclusion:
# (A) self row included in kd group: dual over self+joint+kd_wrong_doc all records
# (B) self row excluded: dual over only joint+kd_wrong_doc (or just kd_wrong_doc?)
# Per G6: "脚本 _kd_arm 把 self 行也纳入 kd 组" → the script includes self rows in kd group
#口径 A: all 3 arms combined (self+joint+kd_wrong_doc) - n=120
#口径 B: only kd_wrong_doc arm - n=40 (wait, G6 says n=60)
# Actually G6 says "仅 kd_wrong_doc 臂为 0.167/0.250/0.200（n=60）"
# n=60 suggests 2 arms combined: joint + kd_wrong_doc = 60 (30+30? no, 40+40=80)
# Hmm, maybe the K1 runs have different structure. Let me compute from data.

k1_run_ids = ['audit3_K1_s0', 'audit3_K1_s1', 'audit3_K1_s2']

t4_rows = []
for seed, run_id in enumerate(k1_run_ids):
    # Get all records for this run
    all_recs = [r for r in records if r['run_id'] == run_id]
    arms_present = set(r['arm'] for r in all_recs)
    
    # 口径 A: self included → all records (self + joint + kd_wrong_doc)
    da_a, na_a = dual_rate_all(all_recs)
    db_a, nb_a = dual_rate_excl_mf_false(all_recs)
    
    # 口径 B: self excluded → only joint + kd_wrong_doc
    non_self = [r for r in all_recs if r['arm'] != 'self']
    da_b, na_b = dual_rate_all(non_self)
    db_b, nb_b = dual_rate_excl_mf_false(non_self)
    
    # Also: only kd_wrong_doc arm
    kd_only = [r for r in all_recs if r['arm'] == 'kd_wrong_doc']
    da_kd, na_kd = dual_rate_all(kd_only)
    db_kd, nb_kd = dual_rate_excl_mf_false(kd_only)
    
    # Self arm only
    self_only = [r for r in all_recs if r['arm'] == 'self']
    da_self, na_self = dual_rate_all(self_only)
    
    # Joint arm only
    joint_only = [r for r in all_recs if r['arm'] == 'joint']
    da_joint, na_joint = dual_rate_all(joint_only)
    
    row = {
        'seed': seed,
        'run_id': run_id,
        'arms_present': '|'.join(sorted(arms_present)),
        'n_total': len(all_recs),
        # Self arm
        'Self_dual_a': fmt_pct(da_self),
        'Self_n_a': na_self,
        # Joint arm
        'Joint_dual_a': fmt_pct(da_joint),
        'Joint_n_a': na_joint,
        # kd_wrong_doc arm only
        'kd_wrong_doc_dual_a': fmt_pct(da_kd),
        'kd_wrong_doc_n_a': na_kd,
        'kd_wrong_doc_dual_b': fmt_pct(db_kd),
        'kd_wrong_doc_n_b': nb_kd,
        # 口径 A: self included (all arms)
        'calA_dual_a': fmt_pct(da_a),
        'calA_n_a': na_a,
        'calA_dual_b': fmt_pct(db_a),
        'calA_n_b': nb_a,
        # 口径 B: self excluded (joint + kd_wrong_doc)
        'calB_dual_a': fmt_pct(da_b),
        'calB_n_a': na_b,
        'calB_dual_b': fmt_pct(db_b),
        'calB_n_b': nb_b,
    }
    t4_rows.append(row)

# Write T4
with open(os.path.join(OUTDIR, 'T4_K1.csv'), 'w', newline='') as f:
    fieldnames = ['seed', 'run_id', 'arms_present', 'n_total',
                  'Self_dual_a', 'Self_n_a', 'Joint_dual_a', 'Joint_n_a',
                  'kd_wrong_doc_dual_a', 'kd_wrong_doc_n_a', 'kd_wrong_doc_dual_b', 'kd_wrong_doc_n_b',
                  'calA_dual_a', 'calA_n_a', 'calA_dual_b', 'calA_n_b',
                  'calB_dual_a', 'calB_n_a', 'calB_dual_b', 'calB_n_b']
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    w.writerows(t4_rows)

# ========== Markdown versions ==========
def csv_to_md(csv_path):
    with open(csv_path, encoding='utf-8' if os.path.basename(csv_path) == 'T2_E2.csv' else None) as f:
        reader = csv.reader(f)
        rows = list(reader)
    if not rows:
        return ''
    header = rows[0]
    lines = []
    lines.append('| ' + ' | '.join(header) + ' |')
    lines.append('| ' + ' | '.join(['---'] * len(header)) + ' |')
    for row in rows[1:]:
        lines.append('| ' + ' | '.join(row) + ' |')
    return '\n'.join(lines)

for tbl in ['T1_E1', 'T2_E2', 'T3_E5', 'T4_K1']:
    csv_path = os.path.join(OUTDIR, f'{tbl}.csv')
    md_path = os.path.join(OUTDIR, f'{tbl}.md')
    note = "`L_a_pp` 与 `L_b_pp` 为 Self − Joint（百分点）。Dual 列为比例。\n\n" if tbl == "T2_E2" else ""
    md_content = f"# DRAFT — 待 G6 与 dual 分母核查\n\n{note}{csv_to_md(csv_path)}\n"
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(md_content)

# ========== README ==========
readme = """# DRAFT — 待 G6 与 dual 分母核查

> **状态**：草稿。数字仅从 `scores_tidy.jsonl` 重算，不手抄、不估计。
> **未决项**：见 G6 六项（docs/audit/audit3_orchestration_status.md §3），均未解决，不得写入论文。

## 来源

- 数据：`reports/data/gpu_experiments/audit3_v1/processed/scores_tidy.jsonl`（6600 行）
- 元数据：`reports/data/gpu_experiments/audit3_v1/processed/runs_summary.csv`（55 runs）
- 重算脚本：`reports/figures/audit3_draft/tables/_analyze.py`

## dual_correct 两种口径

- **口径 a**（全部记录）：`dual_correct` 在所有记录上计算比率
- **口径 b**（排除 must_flip=False）：排除 `correct_A == correct_B`（即 F5 负控对 `A/B`）的记录后计算

## 表清单

| 表 | 内容 | 行数 |
|---|---|---|
"""

# Count rows
for tbl, path in [('T1_E1', 'T1_E1.csv'), ('T2_E2', 'T2_E2.csv'), ('T3_E5', 'T3_E5.csv'), ('T4_K1', 'T4_K1.csv')]:
    with open(os.path.join(OUTDIR, path), encoding='utf-8' if os.path.basename(os.path.join(OUTDIR, path)) == 'T2_E2.csv' else None) as f:
        n = sum(1 for _ in f) - 1  # minus header
    readme += f"| {tbl} | {'C1/C2/C3 per seed' if 'T1' in tbl else 'M0-M6 per seed' if 'T2' in tbl else 'V0-V4 per seed' if 'T3' in tbl else 'K1 三格+两口径'} | {n} |\n"

readme += """
## 待核查项（G6 六项未决不一致）

1. **K1 口径**：脚本 `_kd_arm` 把 self 行也纳入 kd 组 → dual 0.492/0.575/0.500（n=120）；仅 kd_wrong_doc 臂 → 0.167/0.250/0.200（n=60）。本表列出两口径（calA=含self, calB=不含self）供 PI 裁定。
2. **M0 来源**：分析脚本 M0 复用 audit_2x2_A11（dual 0.417/0.283/0.383），而本轮 audit3_M0（dual 从 jsonl 重算）并列。本表只从 audit3 jsonl 重算。
3. **M3 λ=1e-3 缺格**：统一表 λ=1e-3 三 seed 为 null（M0 属另一来源），本表标 NA。
4. **K3/K4、E5 V3/V4**：无产物输入，全部 null/待注册。
5. **E5 口径**：`n_train_families_actual=null`，drop 计数原样带出。本表标注 sample_insufficient。
6. **E4**：占位待注册，未运行。本表不出现 E4。

## 聚类口径

- 聚类变量：`template_family`（16 族）
- exploratory 标签保留（E1 全 7 格 exploratory=true，因 8 族<24）

## R²

R² 不在 `scores_tidy.jsonl` 中，T1 表 R² 列标 NA。需从 run config JSON 获取（不在本表输入范围内）。

## 约束遵守

- 不改 `configs/prereg/*`
- 不改 `docs/protocol.md`
- 不跑 GPU 或训练
- seed 逐个列出，不跨 seed 平均
- E4 不出现在任何表中
"""

with open(os.path.join(OUTDIR, 'README.md'), 'w', encoding='utf-8') as f:
    f.write(readme)

# ========== Summary statistics ==========
print("=" * 60)
print("TABLE ROW COUNTS")
for tbl, path in [('T1_E1', 'T1_E1.csv'), ('T2_E2', 'T2_E2.csv'), ('T3_E5', 'T3_E5.csv'), ('T4_K1', 'T4_K1.csv')]:
    with open(os.path.join(OUTDIR, path), encoding='utf-8' if os.path.basename(os.path.join(OUTDIR, path)) == 'T2_E2.csv' else None) as f:
        n = sum(1 for _ in f) - 1
    print(f"  {tbl}: {n} rows")

print()
print("DUAL 口径 DIFFERENCES (dual_a - dual_b) per cell:")
print("  T1_E1:")
for row in t1_rows:
    ja = row['Joint_dual_a']; jb = row['Joint_dual_b']
    sa = row['Self_dual_a']; sb = row['Self_dual_b']
    if ja != 'NA' and jb != 'NA':
        diff_j = float(ja) - float(jb)
    else:
        diff_j = None
    if sa != 'NA' and sb != 'NA':
        diff_s = float(sa) - float(sb)
    else:
        diff_s = None
    print(f"    {row['cell']}: Joint Δ={diff_j}, Self Δ={diff_s}")

print("  T2_E2 (non-NA cells only, first 5):")
non_na_t2 = [r for r in t2_rows if r['Joint_dual_a'] != 'NA'][:5]
for row in non_na_t2:
    ja = float(row['Joint_dual_a']); jb = float(row['Joint_dual_b'])
    print(f"    {row['cell']} s{row['seed']}: Joint Δ={ja-jb:.4f}")

print("  T3_E5:")
for row in t3_rows:
    if row['Joint_dual_a'] != 'NA':
        ja = float(row['Joint_dual_a']); jb = float(row['Joint_dual_b'])
        print(f"    {row['cell']} s{row['seed']}: Joint Δ={ja-jb:.4f}")

print("  T4_K1:")
for row in t4_rows:
    ca_a = float(row['calA_dual_a']); ca_b = float(row['calA_dual_b'])
    cb_a = float(row['calB_dual_a']); cb_b = float(row['calB_dual_b'])
    print(f"    s{row['seed']}: calA Δ={ca_a-ca_b:.4f}, calB Δ={cb_a-cb_b:.4f}")

print()
print("G6 DISCLOSURE ITEMS: 6 (all listed in README)")
print()
print("DONE. Files written to:", OUTDIR)
