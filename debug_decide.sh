#!/bin/bash
# 详细诊断 decide 接口，让 LLM 输出更多调试信息
PREFS='{"preferences":["食物放在冰箱旁边的台面上","杯子放靠近水槽的地方","蔬菜放进冰箱"]}'
echo "=== POST /api/llm/decide ==="
curl -sv --max-time 120 -X POST http://127.0.0.1:5000/api/llm/decide \
  -H "Content-Type: application/json" \
  -d "$PREFS" 2>&1 | python3 -c "
import sys
data = sys.stdin.read()
# 找到 JSON 体
import re, json
m = re.search(r'\{.*\}', data, re.DOTALL)
if m:
    try:
        d = json.loads(m.group(0))
        res = d.get('result', {})
        diag = res.get('diagnostics', {})
        print('source:', res.get('source'))
        print('model:', diag.get('model'))
        print('provider:', diag.get('provider'))
        print('parsed_ok:', diag.get('parsed_ok'))
        print('fallback_used:', diag.get('fallback_used'))
        print('last_error:', diag.get('last_error'))
        raw = diag.get('raw_llm_output') or diag.get('first_raw_llm_output', '')
        if raw:
            print('raw_llm[:500]:', str(raw)[:500])
        else:
            print('raw_llm: EMPTY/NONE')
        locs = diag.get('available_locations', [])
        print('available_locations count:', len(locs))
        print('available_locations[:8]:', locs[:8])
        cmds = res.get('commands', [])
        print('commands count:', len(cmds))
        for c in cmds[:5]:
            print(' -', c.get('item'), '->', c.get('target_location'), '| valid:', c.get('location_valid'))
    except Exception as e:
        print('JSON parse error:', e)
        print(data[-1000:])
else:
    print('No JSON found')
    print(data[-800:])
"

