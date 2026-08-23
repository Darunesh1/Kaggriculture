#!/usr/bin/env bash
# Create the labels and milestones the tracking workflow assumes.
#
# Uses the REST API directly so it works without the gh CLI (note: `gh` is
# aliased to `git push` in this shell -- do not rely on it).
#
#   GITHUB_TOKEN=ghp_xxx REPO=Darunesh1/Kaggriculture bash tools/setup_github.sh
#
# Token needs the `repo` scope. Idempotent: re-running just updates.

set -euo pipefail
: "${GITHUB_TOKEN:?set GITHUB_TOKEN}"
REPO="${REPO:-Darunesh1/Kaggriculture}"
API="https://api.github.com/repos/${REPO}"

api() {
  curl -sS -X "$1" "$2" \
    -H "Authorization: Bearer ${GITHUB_TOKEN}" \
    -H "Accept: application/vnd.github+json" \
    -H "X-GitHub-Api-Version: 2022-11-28" \
    ${3:+-d "$3"}
}

label() {  # name colour description
  api POST "${API}/labels" "{\"name\":\"$1\",\"color\":\"$2\",\"description\":\"$3\"}" >/dev/null 2>&1 \
    || api PATCH "${API}/labels/$(printf %s "$1" | sed 's/ /%20/g')" \
         "{\"new_name\":\"$1\",\"color\":\"$2\",\"description\":\"$3\"}" >/dev/null
  echo "label: $1"
}

milestone() {  # title due-date description
  existing=$(api GET "${API}/milestones?state=all" | grep -o "\"title\": \"$1\"" || true)
  if [ -z "$existing" ]; then
    api POST "${API}/milestones" \
      "{\"title\":\"$1\",\"due_on\":\"$2\",\"description\":\"$3\"}" >/dev/null
  fi
  echo "milestone: $1 (due $2)"
}

# Areas map to the parts of the game that can independently be got wrong.
label "area:market"   "1d76db" "Pricing, sale timing, market depth"
label "area:crops"    "0e8a16" "Crop selection, watering, fertilizer"
label "area:animals"  "d93f0b" "Livestock, feeding, care, fertilizer income"
label "area:labor"    "5319e7" "Hired hands, task assignment, routing"
label "area:land"     "b60205" "Quadrant purchases, tile allocation"
label "area:infra"    "666666" "Tooling, CI, tracking, packaging"

label "status:testing"  "fbca04" "Being measured"
label "status:measured" "0052cc" "Has a number attached"
label "status:shipped"  "0e8a16" "Merged and submitted"
label "status:rejected" "e4e669" "Measured, did not help"

label "needs-arena"      "c5def5" "Adding this label runs the arena workflow on the PR"
label "submission-error" "b60205" "Opened automatically when a submission errors"

# Real competition dates (all 23:59 UTC on the stated day).
milestone "M1 Baseline shipped"           "2026-08-27T23:59:00Z" "Baseline agent submitted, tracking loop verified end to end"
milestone "M2 Economy model"              "2026-09-06T23:59:00Z" "Sale pacing and crop mix driven by market depth"
milestone "M3 Scale-up"                   "2026-09-15T23:59:00Z" "Hired hands, animals, land expansion"
milestone "Entry Deadline 2026-09-23"     "2026-09-23T23:59:00Z" "Rules acceptance and team merger deadline"
milestone "Final Submission 2026-09-30"   "2026-09-30T23:59:00Z" "Last day to submit; pick the 2 finals"

echo
echo "Remaining manual steps (not available via this script's token scope):"
echo "  1. Settings > General > Change visibility > Private"
echo "  2. Settings > Secrets and variables > Actions > New secret: KAGGLE_API_TOKEN"
echo "  3. Same page > Variables > New variable: KAGGLE_TEAM = <your Kaggle team name>"
echo "  4. Settings > Branches > protect 'main': require the 'ci' check, block force-push"
