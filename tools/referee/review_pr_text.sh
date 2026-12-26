#!/usr/bin/env bash
# Prints body size, changed files, docstring cap and growth faults, and new-comment faults for one pull request.
set -u
PR="${1:?pr number}"
DOC="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
R="$(cd "$(dirname "$0")" && pwd)"
cd "$DOC" || exit 2
mkdir -p artifacts/referee
git fetch -q origin
B=$(gh pr view "$PR" --json headRefName --jq .headRefName)
echo "PR $PR branch $B head $(git rev-parse --short=8 "origin/$B") state $(gh pr view "$PR" --json mergeStateStatus --jq .mergeStateStatus)"
gh pr view "$PR" --json body --jq .body > "artifacts/referee/pr${PR}_body.md"
PYTHONIOENCODING=utf-8 python -c "import re,sys; t=open(sys.argv[1],encoding='utf-8').read(); print('body words', len(re.findall(r'\S+', t)), 'table rows', sum(1 for l in t.splitlines() if l.strip().startswith('|')))" "artifacts/referee/pr${PR}_body.md"
git diff --name-only "origin/current...origin/$B" > "artifacts/referee/pr${PR}_files.txt"
echo "files: $(wc -l < "artifacts/referee/pr${PR}_files.txt")"
grep '\.py$' "artifacts/referee/pr${PR}_files.txt" | tr '\n' ' ' > "artifacts/referee/pr${PR}_py.txt"
python "$R/docstring_cap_check.py" origin/current "origin/$B" $(cat "artifacts/referee/pr${PR}_py.txt") > "artifacts/referee/pr${PR}_cap.txt" 2>&1
tail -1 "artifacts/referee/pr${PR}_cap.txt"
grep -o '^[^:]*: [A-Za-z_][A-Za-z_0-9.]*' "artifacts/referee/pr${PR}_cap.txt" | sed 's/: /::/' | tr '\n' ' ' > "artifacts/referee/pr${PR}_names.txt"
if [ -s "artifacts/referee/pr${PR}_names.txt" ]; then
  python "$R/docstring_growth.py" origin/current "origin/$B" $(cat "artifacts/referee/pr${PR}_names.txt")
fi
for f in $(grep "<module>" "artifacts/referee/pr${PR}_cap.txt" | cut -d: -f1); do
  echo "module $f: $(python "$R/module_docstring_words.py" origin/current "origin/$B" "$f" 2>&1 | tr '\n' ' ')"
done
git diff "origin/current...origin/$B" -- $(cat "artifacts/referee/pr${PR}_py.txt") > "artifacts/referee/pr${PR}.diff"
python "$R/added_comment_word_counts.py" "artifacts/referee/pr${PR}.diff" | tail -3 | cut -c1-240
