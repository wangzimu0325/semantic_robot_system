#!/bin/bash
echo "=== check_model ==="
curl -s --max-time 50 \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{"model_id":"glm-4-flash"}' \
  http://127.0.0.1:5000/api/llm/check_model
echo ""

