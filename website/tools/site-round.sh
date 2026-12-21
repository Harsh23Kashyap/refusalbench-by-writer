#!/usr/bin/env bash
# One browser round in one prt heavy slot: site-round.sh quick|verify|check|gate|qa ... (logs in .round/)
set -u
UI=~/.claude/skills/ui
SITE="$(cd "$(dirname "$0")/.." && pwd)"
PKG="$(cd "$SITE/.." && pwd)"
CAT="RefusalBench reproduction study"; PRIMARY="Compare the four writers"
mkdir -p "$SITE/.round"
cd "$SITE"
for step in "$@"; do
  echo "== $step $(date +%H:%M:%S)"
  case "$step" in
    quick) bash "$UI/site/taste.sh" quick dist/index.html tech > .round/quick.log 2>&1; tail -40 .round/quick.log ;;
    verify) node "$UI/site/verify.mjs" --project "$SITE" --min-seo 60 --out "$SITE/.site-verify" > .round/verify.log 2>&1; tail -30 .round/verify.log ;;
    check) timeout 900 bash "$UI/site/taste.sh" check dist/index.html tech "$CAT" "$PRIMARY" > .round/check.log 2>&1; tail -60 .round/check.log ;;
    gate) timeout 900 bash "$UI/site/taste.sh" gate dist/index.html > .round/gate.log 2>&1; tail -60 .round/gate.log ;;
    shoot) for w in 1440 390; do timeout 300 node "$UI/site/taste/scripts/shoot.mjs" --url dist/index.html --w "$w" --out "shots/$w.png" --profile .taste-skill/chrome-check > ".round/shoot-$w.log" 2>&1; echo "shoot $w exit $?"; done ;;
    qa) (cd ../../toolkit/qa && timeout 900 node qa.mjs "$PKG") > .round/qa.log 2>&1; tail -50 .round/qa.log ;;
  esac
done
echo "== done $(date +%H:%M:%S)"
