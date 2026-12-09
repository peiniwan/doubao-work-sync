#!/usr/bin/env bash
# 云端收尾：提交并推送仓库里的改动（记忆、文档、技能）
# 用法： bash tools/sync-cloud.sh
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
[ -f "$HERE/../sync.env" ] && . "$HERE/../sync.env"
REPO="${REPO:-$HOME/skill-sync}"
cd "$REPO" || exit 1

[ -z "$(git remote 2>/dev/null)" ] && { echo "!! 没有远端，跳过推送"; exit 0; }

git pull --rebase --autostash 2>&1 | tail -3
git add -A
if git diff --cached --quiet; then
  echo "无改动"
  exit 0
fi
git commit -m "cloud sync $(date '+%Y-%m-%d %H:%M')" 2>&1 | tail -2
git push 2>&1 | tail -3
