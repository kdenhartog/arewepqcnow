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
  "NSA" "CISA" "NIST" "ONCD"
)
SITES_QUERY="${SITES_QUERY:-post-quantum announcement}"
BX="$(command -v bx || true)"
[ -n "$BX" ] || BX="$(ls "$HOME"/.nvm/versions/node/*/bin/bx 2>/dev/null | sort | tail -1)"
[ -n "$BX" ] || { echo "bx not found; install @brave/brave-search-cli" >&2; exit 1; }
: > "$OUT"
for org in "${ORGS[@]}"; do
  echo "## $org" >> "$OUT"
  if ! "$BX" web "post-quantum root certificate announcement $org" --count 5 --freshness "$FRESHNESS" 2>/dev/null \
      | jq -r '.web.results[]? | "- [\(.title // "untitled")](\(.url)) :: \(.description // "")"' >> "$OUT"; then
    echo "- (bx search failed for $org)" >> "$OUT"
  fi
  echo >> "$OUT"
done
python3 - "$OUT" "$FRESHNESS" "$SITES_QUERY" "$BX" <<'PY'
import json, subprocess, sys

out, freshness, sites_query, bx = sys.argv[1:5]
for site in json.load(open("data/latest.json"))["sites"]:
    domain = site["domain"]
    with open(out, "a") as f:
        f.write(f"## site:{domain}\n")
    res = subprocess.run(
        [bx, "web", f"{sites_query} {domain}", "--count", "3",
         "--freshness", freshness],
        capture_output=True, text=True)
    with open(out, "a") as f:
        if res.returncode:
            f.write("- (bx search failed for site:%s)\n\n" % domain)
        else:
            try:
                results = json.loads(res.stdout).get("web", {}).get("results", [])
            except json.JSONDecodeError:
                results = []
            for r in results:
                f.write("- [%s](%s) :: %s\n" % (r.get("title") or "untitled",
                                                r.get("url"), r.get("description") or ""))
            f.write("\n")
PY
echo "candidates written: $OUT"
