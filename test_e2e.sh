#!/bin/bash
echo "=== SCENE STATE ==="
curl -s --max-time 15 http://127.0.0.1:5000/api/scene/state | python3 -c "
import sys,json
try:
    d=json.load(sys.stdin)
    sim=d.get('simulator',{})
    print('backend:', sim.get('backend'))
    print('scene:', sim.get('scene'))
    recs = sim.get('dynamic_receptacles',[])
    print('receptacles count:', len(recs))
    for r in recs[:10]:
        print('  -', r.get('label','?'), '| aliases:', r.get('aliases',[])[:3])
    locs=d.get('available_locations',[])
    print('available_locations:', locs[:8])
except Exception as e:
    print('ERR:', e)
"
echo ""

echo "=== LLM SUMMARIZE ==="
PREFS='{"preferences":["食物放在冰箱旁边的台面上","杯子放靠近水槽的地方","蔬菜放进冰箱"]}'
curl -s --max-time 90 -X POST http://127.0.0.1:5000/api/llm/decide \
  -H "Content-Type: application/json" \
  -d "$PREFS" | python3 -c "
import sys,json
try:
    d=json.load(sys.stdin)
    print('decide success:', d.get('success'))
    res=d.get('result',{})
    diag=res.get('diagnostics',{})
    print('source:', diag.get('source'))
    print('model:', diag.get('model'))
    locs=diag.get('available_locations',[])
    print('available_locations[:5]:', locs[:5])
    cmds=res.get('commands',[])
    print('commands count:', len(cmds))
    for c in cmds[:4]:
        print('  -', c.get('item'), '->', c.get('target_location'))
    raw=diag.get('raw_llm_output','')
    if raw:
        print('raw_llm[:200]:', str(raw)[:200])
except Exception as e:
    print('ERR:', e)
    import traceback; traceback.print_exc()
"
echo ""

