#!/bin/bash
echo "=== LOG ==="
cat /tmp/flask_thor.log 2>/dev/null || echo "(no log)"
echo ""
echo "=== PS ==="
ps aux | grep python3 | grep -v grep || echo "no python3 running"
echo ""
echo "=== PORT ==="
ss -ltnp 2>/dev/null | grep 5000 || echo "port 5000 not listening"

