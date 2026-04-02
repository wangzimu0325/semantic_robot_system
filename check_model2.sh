#!/bin/bash
DATA='{"model_id":"glm-4-flash"}'
echo "Sending: $DATA"
curl -v \
  -X POST \
  -H "Content-Type: application/json" \
  -d "$DATA" \
  http://127.0.0.1:5000/api/llm/check_model 2>&1

