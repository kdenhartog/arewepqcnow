#!/usr/bin/env bash
# Weekly announcement candidate scan via bx (Brave Search).
# LOCAL ONLY: bx's key is resolved through the Proton Pass gate, which does not
# exist in CI. Run weekly; review candidates; curate data/announcements.json by hand.
set -u -o pipefail
cd "$(dirname "$0")/.."
FRESHNESS="${FRESHNESS:-pw}"   # pw=past week (weekly cadence); FRESHNESS=py to seed
OUT="data/scan-candidates-$(date +%F).md"
ORGS=(
  "Google Trust Services" "Amazon Trust Services" "Anthropic" "Apple" "Cloudflare"
  "Microsoft" "OpenAI" "Oracle" "DigiCert" "Entrust" "Sectigo" "Lets Encrypt"
)
: > "$OUT"
for org in "${ORGS[@]}"; do
  echo "## $org" >> "$OUT"
  if ! bx web "post-quantum root certificate announcement $org" --count 5 --freshness "$FRESHNESS" 2>/dev/null \
      | jq -r '.web.results[]? | "- [\(.title // "untitled")](\(.url)) :: \(.description // "")"' >> "$OUT"; then
    echo "- (bx search failed for $org)" >> "$OUT"
  fi
  echo >> "$OUT"
done
echo "candidates written: $OUT"
