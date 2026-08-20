#!/usr/bin/env bash
# Tag, build, verify and submit — the local equivalent of the submit workflow.
#
#   bash tools/submit.sh "hired hands on carrot loop"
#
# Guards against the two ways a submission gets wasted: submitting a dirty tree
# (the build stamp then points at nothing) and submitting when the daily quota
# is already spent.

set -euo pipefail
cd "$(dirname "$0")/.."
MESSAGE="${1:?usage: submit.sh \"one-line description\"}"
COMP=kaggriculture
PY="${PY:-.venv/bin/python}"
KG="${KG:-.venv/bin/kaggle}"

[ -z "$(git status --porcelain)" ] || { echo "FAIL: commit your work first" >&2; exit 1; }
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || echo "warning: not on main"

# Tags are sub/<date>-<letter>; find the next free letter for today.
DATE=$(date -u +%Y-%m-%d)
for L in a b c d e f g h; do
  TAG="sub/${DATE}-${L}"
  git rev-parse -q --verify "refs/tags/${TAG}" >/dev/null || break
done
echo "tag: ${TAG}"

echo "--- submissions already made ---"
"$KG" competitions submissions "$COMP" --page-size 10 || true
echo
read -r -p "Only the newest 2 submissions stay active. Continue? [y/N] " ok
[ "$ok" = "y" ] || { echo "aborted"; exit 1; }

git tag -a "$TAG" -m "$MESSAGE"
"$PY" tools/package.py --tag "$TAG"
"$KG" competitions submit "$COMP" -f submission/submission.tar.gz -m "${TAG} | ${MESSAGE}"
git push origin main "$TAG"

echo "waiting for Kaggle to register the submission..."
sleep 30
"$PY" tools/sync_tracking.py || true
git add tracking/ && git diff --cached --quiet || {
  git commit -m "chore(tracking): record ${TAG} [skip ci]"
  git push
}
echo "done: ${TAG}"
