import csv,sys
from pathlib import Path
def read(p):
    with open(p,encoding='utf-8-sig') as f: return list(csv.DictReader(f))
old,new=map(read,sys.argv[1:3])
target=Path(sys.argv[3])
counters='cycles instret divider taken trap load_use flush i_wait d_wait other'.split()
O={(x['model'].lower(),x['case'],{'tool':'pico2','byte':'rt'}.get(x['method'],x['method'])):x for x in old}
N={(x['variant'].lower(),x['case_id'],x['impl']):x for x in new}
assert len(O)==len(N)==len(old)==len(new)==72 and O.keys()==N.keys()
rows=[]
for key,x in N.items():
    v,c,m=key
    assert x['calls']==O[key]['calls']=='128' and x['i_wait_cfg']==x['d_wait_cfg']=='0'
    assert int(x['cycles'])==sum(int(x[k]) for k in 'instret divider load_use flush i_wait d_wait other'.split())
    delta=[int(x[k])-int(O[key][k]) for k in counters]
    i=511 if m=='rt' else 513
    h=256 if v=='stall' else 0
    assert delta==[i+h,i,0,0,0,h,0,0,0,0],(key,delta)
    rows.append([x['variant'],c,m,*delta,'harness','H1' if m=='rt' else 'H2'])
with (target/'pilot-deltas.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['variant','case_id','impl',*['delta_'+k for k in counters],'category','reason'])
    w.writerows(rows)
checks=[]
for v in ('forward','earlybranch','stall'):
    def diff(m,k):
        return int(N[v,'equal256',m][k])-int(N[v,'equal32',m][k])
    a,b,c,d=diff('pico2','cycles'),diff('pico2','instret'),diff('rt','cycles'),diff('rt','instret')
    assert a==128*56*(11 if v=='stall' else 10) and b==128*56*7 and c==(200704 if v=='earlybranch' else 229376) and d==172032
    checks.append(f'| {v} | {a} | {a//7168} | {b//7168} | {c} | {d} |')
print(*checks,sep='\n')
report="""# Reproducing the memcmp pilot

The T4 runs used rv32im_zicsr, zero instruction and data waits, six inputs, four implementations and 128 calls per interval. The 72 keys match CA2026-memcmp-pilot.csv after mapping byte to rt and tool to pico2. The original difference bytes from pilot/test.c were retained at index 0 (0, 1) and index 255 (255, 254). The new harness fills the equal prefixes with a repeating 23-byte pattern and swaps the pair at the next byte when present. The first mismatch index is preserved. Both before and after each run, check-rv32emu passed 19 programs. Existing tracked edits were unchanged. The build manifest records a working tree with local edits.

## Acceptance checks

Subtract equal32 from equal256. The extra 224 bytes represent 56 words per call, or 7168 words per interval. All fixed checks passed.

| Pipeline | pico2 cycle delta | Cycles/extra word | Instructions/extra word | rt cycle delta | rt instruction delta |
|---|---:|---:|---:|---:|
"""+'\n'.join(checks)+"""

## Why the counts differ

All deltas below are new minus proposal. Every nonzero delta is classified as harness. Divider, taken, trap, flush, I-wait, D-wait and other have zero delta in every row. The cycle partition holds in all 72 intervals. The companion CSV records all ten counters.

* H1. The original runtime loop at 0x80000350 in the proposal ELF has seven instructions per call. The current loop at 0x800001fc has eleven. Loading the volatile function pointer adds one instruction and normalizing the result sign adds three. Both loops initialize the counter and sum inside the interval. The old loop stores the sum to sink before stopping. Removing that store gives 4 × 128 − 1 = 511 additional retired instructions.
* H2. The other three original loops initialize the counter and sum before the interval. The new harness includes both initializations. The delta is 4 × 128 + 2 − 1 = 513 instructions.
* On Stall the extra 256 load_use cycles per interval correspond to two additional dependency stalls per call. The new sign normalization consumes the immediately preceding shift result in sub at 0x80000218. This is consistent with the aggregate difference, but the exact stall PC has not been independently traced. Forward and EarlyBranch have no extra stalls.

## Per-interval differences

| Pipeline | Case | Implementation | Cycles | Instructions | Load-use | Reason |
|---|---|---|---:|---:|---:|---|
"""
report+=''.join(f'| {x[0]} | {x[1]} | {x[2]} | +{x[3]} | +{x[4]} | {x[8]} | {x[-1]} |\n' for x in rows)
(target/'pilot.md').write_text(report.replace('| \n','|\n'))
