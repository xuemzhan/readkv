"""Audit4 leave-one-family and equivalence-margin checks on archived scores."""
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy import stats

from scripts.m2_convention_b import family_of, keep, load_rows, per_pair

ROOT = Path(__file__).resolve().parents[1]


def main():
    result = {"leave_one_family": [], "equivalence": [], "bootstrap": "No new bootstrap; family deletion point estimates and paired family t intervals."}
    lines = [r"\newcommand{\AuditFourLooRows}{%"]
    for cell in ("A00", "A01", "A10", "A11"):
        cells = []
        for seed in range(3):
            pairs = per_pair(load_rows(f"audit_2x2_{cell}_s{seed}"))
            values = {}
            for convention in ("a", "b2"):
                rows = [r for r in pairs.values() if keep(r["slice"], convention)]
                families = sorted({r["family"] for r in rows})
                assert len(families) == (8 if convention == "a" else 6)
                assert len(rows) == (60 if convention == "a" else 46)
                deletion = {f: float(np.mean([100 * (r["self"] - r["joint"]) for r in rows if r["family"] != f])) for f in families}
                values[convention] = {"n_families": len(families), "point_pp": float(np.mean([100*(r['self']-r['joint']) for r in rows])), "delete_family_pp": deletion, "range_pp": [min(deletion.values()), max(deletion.values())]}
            result["leave_one_family"].append({"cell": cell, "seed": seed, **values})
            a, b = values["a"]["range_pp"], values["b2"]["range_pp"]
            cells.append(rf"$[{a[0]:+.1f},{a[1]:+.1f}]$ / $[{b[0]:+.1f},{b[1]:+.1f}]$")
        lines.append(" & ".join([cell, *cells]) + r" \\")
    lines.append("}")
    for seed in range(3):
        rows = load_rows(f"audit_2x2_A11_s{seed}")
        joint = {r['pair_id']: r for r in rows if r['arm']=='joint'}
        for control in ('mismatch', 'zero', 'random'):
            families = defaultdict(list)
            for row in rows:
                if row['arm']==f'control:{control}':
                    families[family_of(row)].append(float(joint[row['pair_id']]['E_CF'])-float(row['E_CF']))
            assert len(families) == 8 and sum(map(len, families.values())) == 60
            means = np.array([np.mean(v) for v in families.values()]); n=len(means)
            mean=float(means.mean()); se=float(stats.sem(means)); half=float(stats.t.ppf(.95,n-1)*se)
            margins = {str(delta):float(max(stats.t.sf((mean+delta)/se,n-1),stats.t.cdf((mean-delta)/se,n-1))) for delta in (.5,1,2,3)}
            result['equivalence'].append({'seed':seed,'control':control,'n_families':n,'mean':mean,'ci90':[mean-half,mean+half],'halfwidth90':half,'smallest_margin_for_ci_inclusion':abs(mean)+half,'tost_p':margins})
    summary=[]
    for delta in (.5,1,2,3):
        ps=np.array([r['tost_p'][str(delta)] for r in result['equivalence']]); order=np.argsort(ps); adjusted=np.empty(len(ps)); adjusted[order]=np.minimum(1,np.maximum.accumulate((len(ps)-np.arange(len(ps)))*ps[order])); summary.append({'margin':delta,'unadjusted_pass':int(sum(ps<.05)),'holm_pass':int(sum(adjusted<.05))})
    result['margin_summary']=summary
    lines.append(r"\newcommand{\AuditFourMarginRows}{%")
    lines.extend(f"{r['margin']:.1f} & {r['unadjusted_pass']} / 9 & {r['holm_pass']} / 9"+r" \\" for r in summary)
    lines.append('}')
    (ROOT/'reports/review/audit4_sensitivity.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    (ROOT/'papers/readkv_v2_arxiv/audit4_sensitivity_rows.tex').write_text('\n'.join(lines)+'\n',encoding='utf8')
    print(json.dumps({'leave_one_family':[(r['cell'],r['seed'],r['a']['range_pp'],r['b2']['range_pp']) for r in result['leave_one_family']], 'margin_summary':summary, 'halfwidth90_range':[min(r['halfwidth90'] for r in result['equivalence']),max(r['halfwidth90'] for r in result['equivalence'])]},indent=2))


if __name__=='__main__':
    main()
