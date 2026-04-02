#!/bin/bash
echo "=== MODELS ==="
curl -s --max-time 10 http://127.0.0.1:5000/api/llm/models
echo ""
echo "=== CHECK glm-4-flash ==="
curl -s --max-time 35 -X POST http://127.0.0.1:5000/api/llm/check_model \
  -H "Content-Type: application/json" \
  -d '{"model_id":"glm-4-flash"}'
echo ""
echo "=== STATUS ==="
curl -s --max-time 10 http://127.0.0.1:5000/api/llm/status
echo ""

