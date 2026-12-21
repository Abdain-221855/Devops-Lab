#!/usr/bin/env bash
# Measure response times of the live API (run from your own computer; needs only curl and python3).
# Usage: scripts/measure_latency.sh http://54.153.251.175 [requests_per_endpoint]
BASE="${1:?usage: measure_latency.sh <base-url> [n]}"; N="${2:-20}"
FEAT='{"Gender":"Female","Customer Type":"Loyal Customer","Type of Travel":"Business travel","Class":"Business","Age":35,"Flight Distance":1200,"Departure Delay in Minutes":0,"Arrival Delay in Minutes":0,"Inflight wifi service":4,"Departure/Arrival time convenient":4,"Ease of Online booking":4,"Gate location":4,"Food and drink":4,"Online boarding":4,"Seat comfort":4,"Inflight entertainment":4,"On-board service":4,"Leg room service":4,"Baggage handling":4,"Checkin service":4,"Inflight service":4,"Cleanliness":4}'
for ep in health catalog predict; do
  for _ in $(seq 1 "$N"); do
    case $ep in
      health)  curl -s -o /dev/null -w '%{time_total}\n' "$BASE/api/health" ;;
      catalog) curl -s -o /dev/null -w '%{time_total}\n' "$BASE/api/catalog/1" ;;
      predict) curl -s -o /dev/null -w '%{time_total}\n' -X POST "$BASE/api/predict" -H 'Content-Type: application/json' -d "$FEAT" ;;
    esac
  done | python3 -c "import sys,statistics as st; v=sorted(float(x)*1000 for x in sys.stdin); print('$ep', 'n=%d'%len(v), 'median_ms=%.1f'%st.median(v), 'min_ms=%.1f'%v[0], 'max_ms=%.1f'%v[-1])"
done
