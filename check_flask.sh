#!/bin/bash
sleep 12
echo "=== LOG ==="
tail -n 30 /tmp/flask_thor.log 2>/dev/null || echo "(no log)"
echo ""
echo "=== STATUS ==="
curl -s --max-time 12 http://127.0.0.1:5000/api/llm/status 2>/dev/null || echo "connection failed"
echo ""
echo "=== MODELS ==="
curl -s --max-time 12 http://127.0.0.1:5000/api/llm/models 2>/dev/null || echo "connection failed"

