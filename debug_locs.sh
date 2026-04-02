#!/bin/bash
# 调试 available_locations 为何为空
curl -s --max-time 15 http://127.0.0.1:5000/api/scene/state | python3 -c "
import sys,json
d=json.load(sys.stdin)
sim=d.get('simulator',{})
recs=sim.get('dynamic_receptacles',[])
print('=== receptacles total:', len(recs))
print()

def looks_like_runtime(text):
    lower = str(text or '').strip().lower()
    if not lower:
        return False,'empty'
    if 'floor' in lower:
        return False,'floor'
    if '|' in lower or '+' in lower:
        return False,'pipe/plus'
    if '_' in lower and '#' not in lower:
        return False,'underscore_no_hash'
    banned = {'bowl','cup','plate','pan','pot','mug'}
    if lower in banned:
        return False,'banned_exact'
    return True,'ok'

labels=[]
for r in recs[:5]:
    primary=str(r.get('label') or r.get('name') or r.get('objectType') or '').strip()
    ok,reason=looks_like_runtime(primary)
    print(f'  primary={repr(primary)} -> ok={ok} reason={reason}')
    if ok:
        labels.append(primary)
    for alias in r.get('aliases',[])[:3]:
        alias_text=str(alias or '').strip()
        ok2,reason2=looks_like_runtime(alias_text)
        print(f'    alias={repr(alias_text)} -> ok={ok2} reason={reason2}')
        if ok2:
            labels.append(alias_text)

print()
print('=== available_locations from state:', d.get('available_locations',[]))
print('=== locally computed labels (first 5 recs):', labels[:10])
"

