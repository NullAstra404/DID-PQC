#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${BASE_URL:-http://localhost:7000}"
SUITE_ID="${SUITE_ID:-ECC_L1_P256}"

echo "[1] Generar DID Issuer y Subject"
ISSUER=$(curl -s -X POST "$BASE_URL/did/generate" \
  -H "Content-Type: application/json" \
  -d "{\"suiteId\":\"$SUITE_ID\"}")

SUBJECT=$(curl -s -X POST "$BASE_URL/did/generate" \
  -H "Content-Type: application/json" \
  -d "{\"suiteId\":\"$SUITE_ID\"}")

ISSUER_DID=$(echo "$ISSUER" | jq -r .did)
ISSUER_PUB=$(echo "$ISSUER" | jq -r .publicKeyB64)
ISSUER_PRIV=$(echo "$ISSUER" | jq -r .privateKeyB64)
SUBJECT_DID=$(echo "$SUBJECT" | jq -r .did)

echo "ISSUER_DID=$ISSUER_DID"
echo "SUBJECT_DID=$SUBJECT_DID"

echo "[2] Emitir VC"
VC_JSON=$(curl -s -X POST "$BASE_URL/vc/issue" \
  -H "Content-Type: application/json" \
  -d "{
    \"suiteId\":\"$SUITE_ID\",
    \"issuerDid\":\"$ISSUER_DID\",
    \"subjectDid\":\"$SUBJECT_DID\",
    \"claims\":{\"name\":\"NullAstra404\",\"scope\":\"demo\"},
    \"issuerPrivateKeyB64\":\"$ISSUER_PRIV\"
  }")

VC_ID=$(echo "$VC_JSON" | jq -r .vcId)
echo "VC_ID=$VC_ID"

echo "[3] Verificar VC (ANTES de revocar) => esperado valid:true"
curl -s -X POST "$BASE_URL/vc/verify" \
  -H "Content-Type: application/json" \
  -d "{
    \"suiteId\":\"$SUITE_ID\",
    \"vc\": $(echo "$VC_JSON" | jq -c .vc),
    \"issuerPublicKeyB64\":\"$ISSUER_PUB\"
  }" | python3 -m json.tool

echo "[4] Revocar VC"
curl -s -X POST "$BASE_URL/vc/revoke" \
  -H "Content-Type: application/json" \
  -d "{\"vcId\":\"$VC_ID\",\"reason\":\"demo revoke\"}" | python3 -m json.tool

echo "[5] Verificar VC (DESPUÉS de revocar) => esperado revoked:true"
curl -s -X POST "$BASE_URL/vc/verify" \
  -H "Content-Type: application/json" \
  -d "{
    \"suiteId\":\"$SUITE_ID\",
    \"vc\": $(echo "$VC_JSON" | jq -c .vc),
    \"issuerPublicKeyB64\":\"$ISSUER_PUB\"
  }" | python3 -m json.tool
