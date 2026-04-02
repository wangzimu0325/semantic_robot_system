#!/bin/bash
# 用最简洁方式抓取 decide 响应，直接输出完整 JSON 不作任何解析
PREFS='{"preferences":["食物放在冰箱旁边的台面上","杯子放靠近水槽的地方","蔬菜放进冰箱"]}'
echo "=== /api/llm/decide raw JSON ==="
curl -s --max-time 120 -X POST http://127.0.0.1:5000/api/llm/decide \
  -H "Content-Type: application/json" \
  -d "$PREFS" > /tmp/decide_raw.json
echo "exit_code=$?"
echo "=== file size ==="
wc -c /tmp/decide_raw.json
echo "=== python parse ==="
python3 << 'PYEOF'
import json
with open('/tmp/decide_raw.json') as f:
    raw = f.read()
print("raw[:300]:", raw[:300])
try:
    d = json.loads(raw)
    res = d.get('result', {})
    diag = res.get('diagnostics', {})
    print("source:", res.get('source'))
    print("model:", diag.get('model'))
    print("provider:", diag.get('provider'))
    print("parsed_ok:", diag.get('parsed_ok'))
    print("fallback_used:", diag.get('fallback_used'))
    print("last_error:", diag.get('last_error'))
    raw_llm = diag.get('raw_llm_output') or diag.get('first_raw_llm_output', '')
    if raw_llm:
        print("raw_llm_output[:300]:", str(raw_llm)[:300])
    else:
        print("raw_llm_output: EMPTY/NONE -> fallback triggered")
    locs = diag.get('available_locations', [])
    print("available_locations count:", len(locs))
    print("available_locations[:8]:", locs[:8])
    cmds = res.get('commands', [])
    print("commands count:", len(cmds))
    for c in cmds[:5]:
        print(" -", c.get('item'), '->', c.get('target_location'), '| valid:', c.get('location_valid'))
except Exception as e:
    print("parse error:", e)
    print("tail raw:", raw[-500:])
PYEOF

