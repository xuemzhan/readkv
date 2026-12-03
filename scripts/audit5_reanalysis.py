"""CPU diagnostics requested by audit5, using archived data only."""
import json
from pathlib import Path

import numpy as np

from scripts import audit2_reanalysis as a

ROOT = a.ROOT


def ci(v):
    return rf"${v[0]:+.1f}\;[{v[1]:+.1f},{v[2]:+.1f}]$"


def main():
    data = a.load_json(a.PAPER / 'evaluation.json')
    out = {'overlap': [], 'interaction': [], 'offset': [], 'normalized_auc': []}
    tex = []
    def macro(name, rows):
        tex.extend([rf'\newcommand{{\{name}}}{{%', *[' & '.join(r)+r' \\' for r in rows], '}'])
    overlap_rows = []
    for cell in a.CELLS:
        cells=[]
        for seed in range(3):
            tr=a.load_corpus('legacy' if cell[1]=='0' else 'fixed','train',seed)
            va=a.load_corpus('legacy' if cell[2]=='0' else 'fixed','val',seed)
            counts={k:len({r[k] for r in tr}&{r[k] for r in va}) for k in ('query',)}
            counts['docs']=len({r[k] for r in tr for k in ('context_A','context_B')}&{r[k] for r in va for k in ('context_A','context_B')})
            counts['entities']=len({r[k] for r in tr for k in ('candidate_A','candidate_B')}&{r[k] for r in va for k in ('candidate_A','candidate_B')})
            out['overlap'].append({'cell':cell,'seed':seed,'n_train':len(tr),'n_val':len(va),**counts})
            cells.append(f"{counts['query']} / {counts['docs']} / {counts['entities']}")
        overlap_rows.append([cell,*cells])
    macro('AuditFiveOverlapRows',overlap_rows)
    interaction=[]
    for seed in range(3):
        z={c:{r['id']:r for r in data['factorial'][f'{c}_{seed}']} for c in a.CELLS}
        def diff(hi,lo):
            assert z[hi].keys()==z[lo].keys()
            return [100*(z[hi][k]['joint']-z[lo][k]['joint']) for k in z[hi]], [z[hi][k]['family'] for k in z[hi]]
        new, nf=diff('A11','A01');old,of=diff('A10','A00')
        value=a.repro.interval(np.array(new),nf,seed,(np.array(old),of))
        out['interaction'].append({'seed':seed,'joint_difference_in_differences_pp':list(value),'definition':'(A11-A01)-(A10-A00), pair within validation version, independent family bootstrap across versions'})
        interaction.append([str(seed),ci(value)])
    macro('AuditFiveInteractionRows',interaction)
    offset_rows=[]; auc_rows=[]
    for label,run,source in [('Affine','p1_clean_mvp_seed','factorial'),('kd-only','p1_kd_clean_mvp_seed','kd')]:
        for seed in range(3):
            records=a.load_rows(a.RUNS/f'{run}{seed}'/'scores.jsonl')
            rows=[r for r in records if r['arm']=='joint' and r['slice_id'] not in ('F5','F6')]
            assert len(rows)==46
            ga=np.array([r['g_trans_A'] for r in rows]);gb=np.array([r['g_trans_B'] for r in rows]);h=(ga+gb)/2
            ca=np.array([r['correct_A']=='A' for r in rows]);cb=np.array([r['correct_B']=='A' for r in rows])
            assert np.all(ca!=cb)
            da=(ga>=0)==ca;db=(gb>=0)==cb;center=((ga-h>=0)==ca)&((gb-h>=0)==cb)
            raw=(da&db).mean();assert abs(raw-np.mean([r['dual_correct'] for r in rows]))<1e-8
            entry={'mapper':label,'seed':seed,'n_pairs':46,'mean_gA_plus_gB':float(np.mean(ga+gb)),'median_abs_gA_plus_gB':float(np.median(abs(ga+gb))),'dual':float(raw),'centered_dual':float(center.mean()),'dA':float(da.mean()),'dB':float(db.mean())};out['offset'].append(entry)
            offset_rows.append([label,str(seed),f"${entry['mean_gA_plus_gB']:+.2f}$",f"${entry['median_abs_gA_plus_gB']:.2f}$",f'${da.mean():.3f}/{db.mean():.3f}$',f'${raw:.3f}/{center.mean():.3f}$'])
            base=data[source][f'A11_{seed}' if source=='factorial' else str(seed)]
            vals=[]
            for excluded in ((),('F5',),('F5','F6')):
                rr=[r for r in base if r['slice'] not in excluded]
                ds=np.array([abs(r['dself']) for r in rr]);ecf=np.array([abs(r['djoint']-r['dself']) for r in rr]);dual=np.array([r['joint'] for r in rr]);fam=[r['family'] for r in rr]
                res=a.boot_stat(-ecf/(ds+1),dual,fam,a.auc_score,n_boot=1000)
                out['normalized_auc'].append({'mapper':label,'seed':seed,'excluded':list(excluded),**res})
                lo,hi=res['ci95_family']; vals.append(rf"${res['point']:.3f}\;[{lo:.3f},{hi:.3f}]$")
            auc_rows.append([label,str(seed),*vals])
    macro('AuditFiveOffsetRows',offset_rows);macro('AuditFiveAucRows',auc_rows)
    (ROOT/'reports/review/audit5_reanalysis.json').write_text(json.dumps(out,indent=2),encoding='utf8')
    (ROOT/'papers/readkv_v2_arxiv/audit5_rows.tex').write_text('\n'.join(tex)+'\n',encoding='utf8')
    print(json.dumps(out,indent=2))


if __name__=='__main__':main()
