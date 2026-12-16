# SETUP —— 给 agent 的执行手册

> 这份文件是写给你（AI agent）的。用户把仓库链接发给你时，按下面顺序执行，**不要跳步、不要凭感觉猜路径**。
> 每一步都有「怎么算成功」。不满足就停下来说明，别报“已完成”。

## 0. 先认清三件事

1. **这是私有仓库**：clone 需要用户已配好的凭据（SSH key 或 PAT）。拉不下来就把报错原文贴给用户，不要尝试公开访问。
2. **技能是目录不是文件**：每个技能一个目录，里面必须有 `SKILL.md`。别只复制 `SKILL.md` 一个文件。
3. **联接优于复制**：本地必须建成目录联接（Windows `mklink /J`，Linux/macOS `ln -s`），复制出来的副本等于第二份真源，早晚分叉。

## 1. 定位「客户端真正读取技能的目录」

不要假设。用下面任一办法实测：

- 在客户端里新建一个空技能，看文件落在哪个目录；
- 或看客户端配置里 `user_skills` / `skills` 的指向（有的客户端用 `.skilldir` 之类的文件记录绝对路径）；
- 或问用户：“你在客户端新建技能后，它在磁盘上的哪个目录？”

拿到后写进 `<仓库>/skilldir.txt`（一行，绝对路径，不带引号）。后续所有脚本都读这个文件。

同一台机器有多个客户端（如 WorkBuddy 用 `~/.workbuddy/skills`，DeepSeek Harness 用 `~/.dsh/skills`）时，逐个确认每个客户端真正读取技能的目录，并各自建联接；体检时用多个 `--target` 一次传入。

**成功判据**：`skilldir.txt` 里的目录存在，且客户端技能列表能看到里面已有的技能。

## 2. 取到仓库

```bash
git clone <repo-url> ~/skill-sync      # Linux/macOS
git clone <repo-url> %USERPROFILE%\skill-sync   # Windows
```

然后复制配置文件：

```bash
cp sync.env.example sync.env
# 编辑 sync.env：REPO 指向仓库绝对路径，SKILL_DIR 指向第 1 步的目录
```

**成功判据**：`ls <repo>/skills` 有内容；`git -C <repo> log -1` 能显示提交。

## 3. 本地建联接

每个 `skills/<name>` 都建一条，一一对应：

```bat
mklink /J "%SKILLDIR%\<name>" "<repo>\skills\<name>"
```

```bash
ln -s "<repo>/skills/<name>" "$SKILL_DIR/<name>"
```

已经有实体目录的（客户端自己建的），**不要直接删**，按这个顺序：

1. 仓库里有同名 → 逐文件对比（`md5sum` / `Get-FileHash` 生成清单）。一致才继续；不一致就**停下来问用户**保留哪份；
2. 把实体目录**改名**成 `<名字>.bak-<时间戳>`（是改名，不是删除，留退路）；
3. 建联接指向仓库；
4. 校验联接 resolve 到仓库目录（见第 6 步）；
5. 确认无误后再删掉 `.bak-*` 备份。

这套流程已经封装成脚本，优先用它，不要手工删目录：

```bash
python tools/relink.py            # dry-run：只列出哪些能转、哪些因内容不同被跳过
python tools/relink.py --apply    # 执行：改名备份 → 建联接 → 校验
python tools/relink.py --clean    # 客户端确认正常后，删掉备份副本
```

**它只处理「内容与仓库完全一致」的实体目录**；内容不同的一律跳过并打印差异，交给用户裁决——这是有意的保守设计。

仓库里没有同名的 → 属于「待收编」，交给第 5 步，不要手动搬。

**成功判据**：联接数量 == `<repo>/skills` 下的目录数。用 `dir /AL` 或 `ls -l | grep '^l'` 数一遍，报给用户具体数字。

## 4. 注册定时任务

Windows：

```bat
schtasks /create /tn SkillSync /tr "%USERPROFILE%\skill-sync\tools\sync-local.bat" /sc minute /mo 30 /f
schtasks /query /tn SkillSync /fo LIST
```

Linux / macOS：

```
*/30 * * * * bash ~/skill-sync/tools/sync-local.sh
```

云端（Linux 沙箱）：

```
0 3 * * * bash ~/skill-sync/tools/setup-cloud.sh >> ~/skill-sync/sync.log 2>&1
```

**成功判据**：查询命令能看到任务且状态正常；下次执行时间不是空。

⚠️ 首次 `git push` 要凭据。定时任务没有窗口，凭据没存会**静默失败**。所以先在普通终端里手动 `git push` 一次，弹出登录就登录，成功后再依赖定时任务。

## 5. 云端安装

```bash
bash ~/skill-sync/tools/setup-cloud.sh
```

它会：读 `sync.env` → 收编沙箱里新出现的技能（搬进仓库并推送）→ `pull` → 把 `skills/*` 逐个装到 `SKILL_DIR`。

**成功判据**：`ls -1 "$SKILL_DIR" | wc -l` 与 `ls -1 <repo>/skills | wc -l` 相等。

## 6. 自检并汇报

```bash
git -C <repo> status --porcelain     # 应为空
git -C <repo> log --oneline -1
ls -1 <repo>/skills | wc -l
python tools/check-links.py          # 体检：数量、指向、断链、真实目录占位
```

比数数量更硬的一条判据：**每一端都 resolve 到仓库里的同一个目录**。

```python
from pathlib import Path
Path("<客户端技能目录>/<名字>").resolve() == Path("<repo>/skills/<名字>").resolve()
```

相等 = 同一个物理目录，改哪边都实时生效；不相等 = 某一端是副本，迟早分叉。

`tools/check-links.py` 做的就是这件事，加 `--fix` 可补建缺失的联接、清掉断链。

给用户的结果只报五行：**仓库路径 / 技能目录 / 联接数量（与仓库目录数是否相等）/ 是否全部 resolve 到仓库 / 定时任务名与下次执行时间**。

## 7. 常见失败与处置

| 现象 | 原因 | 处置 |
|---|---|---|
| 删掉的技能目录又出现 | 客户端有账号级技能库，会按记录重建 | 让用户在客户端技能页面删条目，再删仓库目录 |
| 改名后出现两份 | 改名会新建一条指向同一目录的联接 | 找出目标路径相同的那条，删旧名字 |
| `'ase' is not recognized` 之类 | `.bat` 编码/换行被破坏 | 用 ASCII + CRLF 重写该文件 |
| 定时任务跑完没变化 | 凭据没存，push 静默失败 | 手动 `git push` 一次存凭据，再看 `sync.log` |
| 云端改动隔天消失 | 直接改了副本，被 `pull` 覆盖 | 改仓库，别改副本 |

## 8. 硬约束（违反一定出问题）

- 不复制技能内容到两处；
- 不修改 `tools/` 里的脚本去“绕开”幂等检查；
- 不在仓库里提交 `sync.log`、`sync.env`、`skilldir.txt`；
- 不在没确认的情况下覆盖用户已有的同名技能。
