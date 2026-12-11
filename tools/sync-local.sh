#!/usr/bin/env bash
# 本地（Linux / macOS）：拉取 → 收编新技能 → 补齐软链 → 提交推送
# 依赖 sync.env 的 REPO / SKILL_DIR
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
[ -f "$HERE/../sync.env" ] && . "$HERE/../sync.env"
REPO="${REPO:-$HOME/skill-sync}"
SKILL_DIR="${SKILL_DIR:-$HOME/.config/agent/skills}"
LOG="${LOG:-$REPO/sync.log}"

[ -d "$REPO/.git" ] || { echo "!! 仓库不存在: $REPO"; exit 0; }
mkdir -p "$SKILL_DIR"

echo "==== $(date '+%F %T') ====" >>"$LOG"
git -C "$REPO" pull --rebase --autostash >>"$LOG" 2>&1

# 1) 收编本地新建的技能
bash "$HERE/adopt-skill.sh" >>"$LOG" 2>&1

# 2) 每个仓库技能都要有一条软链
if [ -z "$(find "$REPO/skills" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | head -1)" ]; then
  echo "[!] $REPO/skills 里还没有技能，跳过建链" >>"$LOG"
  exit 0
fi
for d in "$REPO"/skills/*/; do
  [ -d "$d" ] || continue
  name="$(basename "$d")"
  if [ -L "$SKILL_DIR/$name" ]; then
    continue
  elif [ -e "$SKILL_DIR/$name" ]; then
    echo "[WARN] $name 是实体目录，需人工确认后再改软链" >>"$LOG"
  else
    ln -s "$d" "$SKILL_DIR/$name"
    echo "[link] $name" >>"$LOG"
  fi
done

# 3) 提交推送
cd "$REPO" || exit 0
git add -A
if ! git diff --cached --quiet; then
  git commit -m "auto sync $(date '+%F %T')" >>"$LOG" 2>&1
  git push >>"$LOG" 2>&1
fi
