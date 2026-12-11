#!/usr/bin/env bash
# 云端安装：收编新技能 → 拉取仓库 → 把 skills/* 装到技能目录
# 用法： bash tools/setup-cloud.sh [--check]
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
[ -f "$HERE/../sync.env" ] && . "$HERE/../sync.env"
REPO="${REPO:-$HOME/skill-sync}"
SKILL_DIR="${SKILL_DIR:-$HOME/.doubao/agent_mode/workspace/.user_skills}"
CHECK=0
[ "${1:-}" = "--check" ] && CHECK=1

echo "repo     : $REPO"
echo "skill_dir: $SKILL_DIR"

if [ $CHECK -eq 0 ]; then
  echo "-- adopt"
  bash "$HERE/adopt-skill.sh" 2>&1 | tail -5
  echo "-- pull"
  git -C "$REPO" pull --rebase --autostash 2>&1 | tail -3
fi

mkdir -p "$SKILL_DIR"
if [ -z "$(find "$REPO/skills" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | head -1)" ]; then
  echo "[!] $REPO/skills 里还没有技能，无需安装"
  exit 1
fi
for d in "$REPO"/skills/*/; do
  [ -d "$d" ] || continue
  name="$(basename "$d")"
  if [ $CHECK -eq 1 ]; then
    if diff -rq "$d" "$SKILL_DIR/$name" >/dev/null 2>&1; then
      echo "[=] $name 已是最新"
    else
      echo "[!] $name 与仓库不一致"
    fi
    continue
  fi
  rm -rf "${SKILL_DIR:?}/$name"
  cp -a "$d" "$SKILL_DIR/$name"
  echo "[+] $name"
done
