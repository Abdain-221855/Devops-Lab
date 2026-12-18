#!/usr/bin/env bash
# End-to-end assertions against the running Docker Compose stack.
# Usage: run_e2e.sh <frontend-base-url> [<backend-direct-url>]
set -uo pipefail
FRONT="${1:-http://localhost}"
BACK="${2:-}"
FAILS=0
EMAIL="e2e-$(date +%s)-$RANDOM@example.com"
PASS="e2e-password-1"

ok()   { echo "PASS  $1"; }
fail() { echo "FAIL  $1"; FAILS=$((FAILS+1)); }
expect_status() { # name expected actual
  if [ "$2" = "$3" ]; then ok "$1 (HTTP $3)"; else fail "$1 (expected $2, got $3)"; fi
}
expect_contains() { # name haystack needle
  if printf '%s' "$2" | grep -q -- "$3"; then ok "$1"; else fail "$1 (missing: $3)"; fi
}
status() { curl -s -o /dev/null -w '%{http_code}' "$@"; }

FEATURES='{"Gender":"Female","Customer Type":"Loyal Customer","Type of Travel":"Business travel","Class":"Business","Age":35,"Flight Distance":1200,"Departure Delay in Minutes":0,"Arrival Delay in Minutes":0,"Inflight wifi service":4,"Departure/Arrival time convenient":4,"Ease of Online booking":4,"Gate location":4,"Food and drink":4,"Online boarding":4,"Seat comfort":4,"Inflight entertainment":4,"On-board service":4,"Leg room service":4,"Baggage handling":4,"Checkin service":4,"Inflight service":4,"Cleanliness":4}'

if [ "${SKIP_FRONTEND:-0}" != "1" ]; then
  echo "== Frontend =="
  expect_status "frontend index served" 200 "$(status "$FRONT/")"
  expect_contains "frontend is the Angular app" "$(curl -s "$FRONT/")" "airline-root"
fi

echo "== API health (through the frontend reverse proxy) =="
HEALTH=$(curl -s "$FRONT/api/health")
expect_contains "PHP reports ML service up" "$HEALTH" '"ml_service":"up"'

echo "== User registration / login =="
expect_status "register" 201 "$(status -X POST "$FRONT/api/auth/register" -H 'Content-Type: application/json' -d "{\"name\":\"E2E User\",\"email\":\"$EMAIL\",\"password\":\"$PASS\"}")"
expect_status "duplicate register rejected" 409 "$(status -X POST "$FRONT/api/auth/register" -H 'Content-Type: application/json' -d "{\"name\":\"E2E User\",\"email\":\"$EMAIL\",\"password\":\"$PASS\"}")"
expect_status "bad password rejected" 401 "$(status -X POST "$FRONT/api/auth/login" -H 'Content-Type: application/json' -d "{\"email\":\"$EMAIL\",\"password\":\"wrong-password\"}")"
LOGIN=$(curl -s -X POST "$FRONT/api/auth/login" -H 'Content-Type: application/json' -d "{\"email\":\"$EMAIL\",\"password\":\"$PASS\"}")
TOKEN=$(printf '%s' "$LOGIN" | python3 -c 'import sys,json; print(json.load(sys.stdin).get("token",""))')
if [ -n "$TOKEN" ]; then ok "login returns a session token"; else fail "login returns a session token"; fi
AUTH="Authorization: Bearer $TOKEN"
expect_status "authenticated /me" 200 "$(status "$FRONT/api/auth/me" -H "$AUTH")"
expect_status "unauthenticated /me blocked" 401 "$(status "$FRONT/api/auth/me")"

echo "== Catalog listing and details =="
LIST=$(curl -s "$FRONT/api/catalog?per_page=5")
expect_contains "catalog total is 60" "$LIST" '"total":60'
expect_status "catalog filter" 200 "$(status "$FRONT/api/catalog?class=Business")"
DETAIL=$(curl -s "$FRONT/api/catalog/1")
expect_contains "record details include model features" "$DETAIL" '"Flight Distance"'
expect_status "missing record is 404" 404 "$(status "$FRONT/api/catalog/99999")"

echo "== Catalog record management (create / update / delete) =="
expect_status "create record requires auth" 401 "$(status -X POST "$FRONT/api/catalog" -H 'Content-Type: application/json' -d "{\"features\":$FEATURES}")"
expect_status "invalid record rejected" 400 "$(status -X POST "$FRONT/api/catalog" -H "$AUTH" -H 'Content-Type: application/json' -d '{"features":{"Age":35}}')"
NEW=$(curl -s -X POST "$FRONT/api/catalog" -H "$AUTH" -H 'Content-Type: application/json' -d "{\"features\":$FEATURES,\"actual_label\":\"satisfied\"}")
NEWID=$(printf '%s' "$NEW" | python3 -c 'import sys,json; print(json.load(sys.stdin).get("id",""))')
if [ -n "$NEWID" ]; then ok "record created (id $NEWID)"; else fail "record created"; fi
expect_contains "updated label returned" "$(curl -s -X PUT "$FRONT/api/catalog/$NEWID" -H "$AUTH" -H 'Content-Type: application/json' -d '{"actual_label":"neutral or dissatisfied"}')" '"actual_label":"neutral or dissatisfied"'
expect_status "seeded record is read-only" 403 "$(status -X DELETE "$FRONT/api/catalog/1" -H "$AUTH")"
expect_status "delete own record" 200 "$(status -X DELETE "$FRONT/api/catalog/$NEWID" -H "$AUTH")"
expect_status "deleted record is gone" 404 "$(status "$FRONT/api/catalog/$NEWID")"

echo "== Research model inference through PHP =="
PRED=$(curl -s -X POST "$FRONT/api/predict" -H 'Content-Type: application/json' -d "$FEATURES")
expect_contains "prediction label returned" "$PRED" '"prediction"'
expect_contains "probability returned" "$PRED" '"probability_satisfied"'
expect_status "invalid features rejected" 400 "$(status -X POST "$FRONT/api/predict" -H 'Content-Type: application/json' -d '{"Age":35}')"

echo "== Result submission =="
expect_status "submission without auth blocked" 401 "$(status -X POST "$FRONT/api/submissions" -H 'Content-Type: application/json' -d '{"catalog_id":1}')"
SUB=$(curl -s -X POST "$FRONT/api/submissions" -H "$AUTH" -H 'Content-Type: application/json' -d '{"catalog_id":1}')
expect_contains "submission recorded" "$SUB" '"status":"recorded"'
SUBID=$(printf '%s' "$SUB" | python3 -c 'import sys,json; print(json.load(sys.stdin).get("id",""))')
HIST=$(curl -s "$FRONT/api/submissions" -H "$AUTH")
expect_contains "submission appears in history" "$HIST" "\"id\":$SUBID"
expect_status "submission detail" 200 "$(status "$FRONT/api/submissions/$SUBID" -H "$AUTH")"

echo "== CORS =="
CORS=$(curl -s -i -X OPTIONS "${BACK:-$FRONT}/api/predict" -H 'Origin: http://localhost:4200' -H 'Access-Control-Request-Method: POST' | tr -d '\r')
expect_contains "allowed origin gets CORS header" "$CORS" 'Access-Control-Allow-Origin: http://localhost:4200'
EVIL=$(curl -s -i -X OPTIONS "${BACK:-$FRONT}/api/predict" -H 'Origin: http://evil.example' -H 'Access-Control-Request-Method: POST' | tr -d '\r')
if printf '%s' "$EVIL" | grep -qi 'Access-Control-Allow-Origin'; then fail "untrusted origin must not receive CORS header"; else ok "untrusted origin is not granted CORS"; fi

echo
if [ "$FAILS" -eq 0 ]; then echo "E2E RESULT: ALL ASSERTIONS PASSED"; exit 0; fi
echo "E2E RESULT: $FAILS ASSERTION(S) FAILED"; exit 1
