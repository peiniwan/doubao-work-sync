#!/usr/bin/env bash
# 把技能目录里"仓库不存在的技能"收编进仓库
# 用法： bash tools/adopt-skill.sh [--dry-run] [--no-push]
# 依赖：sync.env 里的 REPO / SKILL_DIR（见 sync.env.example）
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
[ -f "$HERE/../sync.env" ] && . "$HERE/../sync.env"
REPO="${REPO:-$HOME/skill-sync}"
SKILL_DIR="${SKILL_DIR:-$HOME/.doubao/agent_mode/workspace/.user_skills}"

DRY=0; PUSH=1
for a in "$@"; do
  case "$a" in
    --dry-run) DRY=1 ;;
    --no-push) PUSH=0 ;;
  esac
done

[ -d "$SKILL_DIR" ] || { echo "!! 技能目录不存在: $SKILL_DIR"; exit 0; }
mkdir -p "$REPO/skills"

n=0
for d in "$SKILL_DIR"/*/; do
  [ -d "$d" ] || continue
  name="$(basename "$d")"
  case "$name" in .*|system) continue ;; esac
  [ -f "$d/SKILL.md" ] || continue
  if [ -e "$REPO/skills/$name" ]; then
    if ! diff -rq "$d" "$REPO/skills/$name" >/dev/null 2>&1; then
      echo "[!] $name 仓库已有且内容不同，跳过（改仓库那份）"
    fi
    continue
  fi
  echo "[+] 收编 $name"
  n=$((n+1))
  [ $DRY -eq 1 ] && continue
  cp -a "$d" "$REPO/skills/$name"
  rm -rf "$d"
  if ! ln -s "$REPO/skills/$name" "$SKILL_DIR/$name" 2>/dev/null; then
    echo "[!] 建软链失败: $name（不要用副本代替，否则出现第二份真源）"
    exit 1
  fi
done

[ $n -eq 0 ] && { echo "没有需要收编的技能"; exit 0; }
[ $DRY -eq 1 ] && { echo "（dry-run，共 $n 个）"; exit 0; }

cd "$REPO" || exit 1
git add -A
git diff --cached --quiet && { echo "无改动"; exit 0; }
git commit -m "adopt skills $(date '+%Y-%m-%d %H:%M')" | tail -2
if [ $PUSH -eq 1 ] && [ -n "$(git remote 2>/dev/null)" ]; then
  git pull --rebase --autostash | tail -2
  git push 2>&1 | tail -2
fi
