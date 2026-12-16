# 🤖 doubao-work-sync

**豆包工作（Doubao Work）多端技能与记忆同步：本机客户端、云端沙箱、同机第二个客户端，三处永远是同一份。**

豆包工作是能跑「技能」的 AI 办公客户端，干活靠两样东西：技能（它读的 `SKILL.md` 加脚本）和记忆（你攒的偏好、结论）。麻烦在于这两样都只活在当前这台机器、这个客户端里：

- 在电脑上攒了一堆技能，换到云端沙箱一个都看不见；
- 云端临时写的，沙箱一回收就没了；
- 同一个平台还开着第二个客户端（比如 WorkBuddy、DeepSeek Harness），又得再复制一遍；
- 聊天原文搬不走，可「上次定的规矩」下次还得重新讲一遍。

这套方案用一个私有 Git 仓库当**唯一真源**，其余位置全是挂载点：本地建联接指进仓库，云端按仓库内容安装并定时拉取。断了、丢了、换机器，重建都是一条命令。

## ✨ 特性

| | 特性 |
|---|---|
| 🎯 | **一份真源** —— 技能、记忆、文档都在一个私有仓库里，不存在「哪份才是最新」的问题 |
| 🔗 | **同机零延迟** —— 本地客户端和同机另一个客户端各自用目录联接指向**同一个** `skills/<name>`，改一边等于改两边 |
| ☁️ | **云端自动追平** —— 一条定时任务：先收编新技能进仓库，再拉取安装；沙箱被回收也能一条命令重建 |
| 🧲 | **自动收编** —— 在任何一端新建的技能会被定时脚本搬进仓库、原位置换成联接，不用手动 `mv` |
| 🛡️ | **同名不覆盖** —— 仓库已有同名且内容不同时跳过并提示，绝不悄悄盖掉你的改动 |
| 🧠 | **记忆分开管** —— `profile.md` 放稳定偏好，`journal/YYYY-MM.md` 放按月结论；聊天原文不同步 |
| 🪶 | **无密钥** —— 仓库里只有脚本和模板，绝对路径、账号、内网 IP 全部留空，由 `sync.env` 填 |
| 🧪 | **可体检** —— `tools/check-links.py` 一条命令核对各端联接的数量、指向、断链和「实体目录占位」，`--fix` 直接补齐 |

## 📋 前置条件

- ✅ 一个**私有** Git 仓库（技能里难免写到本机习惯和内部路径，别用公开库）
- ✅ 本地：Windows（批处理 + 目录联接）或 Linux/macOS（bash + 软链）
- ✅ 云端：任意能 `git clone` 到你仓库的 Linux 沙箱
- ⬜ 本地 `git push` 凭据**提前存好**：定时任务没有交互窗口，凭据缺失会静默失败，只在日志留一行
- ⬜ 需要代理才能访问 Git 托管服务的网络环境：代理要单独写进这个仓库的 git 配置（`git config http.proxy`），计划任务不继承图形界面的代理设置

## 🤖 最快配置：把这段话发给 agent

打开能操作本机的 AI（本地客户端或云端沙箱都行），粘下面这段，把仓库地址换成你自己的：

```
帮我把这个仓库 clone 到 ~/skill-sync，然后严格按仓库里的 SETUP.md 完成多端同步配置：
https://github.com/<you>/doubao-work-sync

要求：
1. 先探测客户端真正读取技能的目录，把绝对路径写进 <仓库>/skilldir.txt，不要猜；
2. 本地把 skills/ 下每个技能建成指向仓库的目录联接（junction / symlink），不要复制；
3. 注册每 30 分钟跑一次的定时任务（Windows 用 schtasks，Linux 用 crontab）；
4. 云端跑一次 tools/setup-cloud.sh，确认技能数与仓库一致；
5. 最后列出：仓库路径、技能目录、联接数量、定时任务名与下次执行时间。
```

agent 会依次做：clone → 探测技能目录 → 建联接 → 注册定时任务 →（云端）安装 → 自检汇报。

**判成功只看最后的自检数字**：联接数 = 仓库 `skills/` 目录数。缺一个就说明那条没建成，别听“配置完成”的口头结论。

## 🛠️ 手动配置

> 两类脚本读不同的配置：Windows 读 `skilldir.txt`（`setup-local.bat` 自动写），Linux / macOS 读 `sync.env`。两个文件都不进版本库，也不需要互相同步。

### 本地

```bash
git clone <your-private-repo> ~/skill-sync
cp sync.env.example sync.env      # 改 REPO / SKILL_DIR
```

Windows：

```bat
tools\setup-local.bat https://github.com/<you>/<repo>.git "C:\path\to\.user_skills"
schtasks /create /tn SkillSync /tr "%USERPROFILE%\skill-sync\tools\sync-local.bat" /sc minute /mo 30 /f
```

Linux / macOS：

```bash
ln -s ~/skill-sync/skills/<name> "$SKILL_DIR/<name>"   # 每个技能一条
crontab -e    # */30 * * * * bash ~/skill-sync/tools/sync-local.sh
```

### 云端

```bash
git clone <your-private-repo> ~/skill-sync
cp sync.env.example sync.env
bash ~/skill-sync/tools/setup-cloud.sh     # 装一遍
crontab -e                                  # 0 3 * * * bash ~/skill-sync/tools/setup-cloud.sh
```

云端脚本的顺序不能反：`setup-cloud.sh` **先**跑 `adopt-skill.sh`（把沙箱里新建的技能搬进仓库并推送），**再** `pull` 安装仓库版本。先 pull 会把云端改动冲掉。

## 🗺️ 三个挂载点

| 挂载点 | 同步方式 | 谁在改 |
|---|---|---|
| 本地客户端 | 目录联接指进仓库 | 日常编辑，改动直接落仓库 |
| 同机另一个客户端 | 同样联接指同一个仓库目录 | 同一物理目录，两边永远一致 |
| 云端沙箱 | 复制安装 + 定时 `pull` | 只读副本，改内容请改仓库 |

记忆同理：两个本地客户端读同一个 `memory/profile.md`，不需要合并；云端定时拉取后覆盖自己那份。

> 同机其它客户端（如 WorkBuddy、DeepSeek Harness）按自己的目录读技能：WorkBuddy 是 `~/.workbuddy/skills`，DeepSeek Harness 是 `~/.dsh/skills`。每个客户端各建一份指向仓库的联接，用 `python tools/check-links.py --target <目录A> --target <目录B>` 一起体检。
> 如果客户端支持用户级的 `AGENTS.md` 全局指令（如 DeepSeek Harness 的 `~/.dsh/AGENTS.md`），可以把 `memory/profile.md` 符号链接过去，每次新会话都会自动带上偏好。

## ⏰ 定时任务

| 端 | 频率 | 做什么 |
|---|---|---|
| 本地 | 每 30 分钟 | 收编新技能 → 补联接 → `pull` → 提交推送 |
| 云端 | 每天一次 | 收编新技能 → `pull` → 按 `skills/*` 重新安装 |

重复跑必须幂等：不能产生重复条目，不能把联接变成实体目录。

## 🧩 四条硬规则

1. **不许出现第二份真源。** 只改仓库那份；联接/副本上的改动要么等于改仓库，要么下次同步被覆盖。
2. **删技能不能只删目录。** 客户端把技能登记在账号侧，目录被删会在一分钟内按记录重建。顺序：客户端技能页删条目 → 删仓库目录 → 推。
3. **同名不同内容人工裁决。** 自动收编遇到同名且内容不同一律跳过并提示。
4. **文档先 `docs/*.md`，再发在线文档，链接回填文件头。** 在线文档是发布层，MD 是存档层。

## 🕳️ 常见坑

- 客户端页面**改名**会生成新名字的联接指向同一目录 → 列表里出现两份“一样”的技能，删旧的那条。
- **在仓库里 `git mv` 改名**：各端链接不会自动跟随，技能会静默消失（客户端不报错，只是列表里没了）。改名后立即跑一次 `tools/check-links.py --fix`。
- 客户端自己建的**实体目录**想改成联接：别手删，跑 `tools/relink.py`（默认 dry-run，只转「内容与仓库完全一致」的，其余跳过并打印差异）。
- 同步脚本只报「完成」不报数量的不要信：路径指错时读到 0 个文件也可能显示成功。
- 定时任务环境里没有代理，`git push` 可能一直失败，日志只留一行；先手动 push 一次确认能通。
- `.bat` 里混中文或换行被二次转换 → `cmd` 报 `'ase' is not recognized` 这类怪错。`.bat` 只用 ASCII，换行固定 CRLF。
- `rmdir` 删非空目录必须 `/S /Q`，否则静默失败。
- 定时任务没有窗口，`git push` 凭据没存就静默失败。
- `git add -A` 会把 `sync.log`、`.tmp*` 混进提交，先写 `.gitignore`。

十条完整版（含「删掉的目录自己长回来」现场记录）见 [`references/pitfalls.md`](references/pitfalls.md)。

## 🧹 卸载

```bat
schtasks /delete /tn SkillSync /f
```

```bash
crontab -e    # 删掉那两行
```

再删各端技能目录里的联接（只删链接，不动实体）。仓库留着当备份也不影响任何东西。

## ❓ FAQ

**技能里含登录态、本机路径怎么办？** 只留本机，不进仓库。

**聊天记录要不要同步？** 不要。体积大、隐私重、复用价值低。同步结论（偏好、决策、踩坑）就够。

**两个客户端能并发改同一个文件吗？** Git 不是实时同步，靠 `pull --rebase --autostash` 兜底，同一文件别在两边同时改。

**云端被回收了怎么办？** 真源在仓库，跑一次 `setup-cloud.sh` 就回来；账号侧的定时任务不受影响。

## License

MIT
