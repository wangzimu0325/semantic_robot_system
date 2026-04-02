#!/bin/bash
echo "=== /api/llm/status ==="
curl -s --max-time 12 http://127.0.0.1:5000/api/llm/status
echo ""
echo "=== /api/llm/models ==="
curl -s --max-time 12 http://127.0.0.1:5000/api/llm/models
echo ""
echo "=== /api/llm/check_model glm-4-flash ==="
curl -s --max-time 35 -X POST http://127.0.0.1:5000/api/llm/check_model \
  -H 'Content-Type: application/json' \
  -d '{"model_id":"glm-4-flash"}'
echo ""

