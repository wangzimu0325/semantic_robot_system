#!/bin/bash
echo "=== SCENE INIT ==="
curl -s --max-time 90 \
  -X POST http://127.0.0.1:5000/api/scene/init \
  -H "Content-Type: application/json" \
  -d '{"num_objects":10,"scene_type":"kitchen"}' | python3 -c "
import sys,json
try:
    d=json.load(sys.stdin)
    print('success:', d.get('success'))
    sim=d.get('simulator',{})
    print('backend:', sim.get('backend'))
    print('scene:', sim.get('scene'))
    err=sim.get('error')
    if err: print('error:', err)
    recs = sim.get('dynamic_receptacles',[])
    print('receptacles:', len(recs))
    for r in recs[:8]:
        print('  -', r.get('label','?'), '|', r.get('aliases',[])[:2])
    objs=sim.get('objects',[])
    print('objects count:', len(objs))
except Exception as e:
    print('PARSE ERROR:', e)
    print('RAW:', sys.stdin.read()[:500])
"
echo ""

