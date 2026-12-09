# doubao-work-sync

把**本地客户端、云端沙箱、同机另一个同源客户端**（例：豆包工作 本地 / 豆包工作 云端 / WorkBuddy）的技能、记忆、文档用 Git 打通的一套做法。

云端沙箱随时可能被回收，装在里面的一切都会消失。本地是唯一稳的落点，但你没开机的时候云端最方便。这套方案的取舍是：**Git 私有仓库当真源，两端都只做挂载点。**

## 它在干什么

```
             Git 私有仓库（唯一真源）
            skills/  memory/  docs/
                  │            │
     本地：junction     云端：定时 pull + 复制安装
     （改内容=改仓库）    （只读副本，下次覆盖）
```

- 本地把每个技能做成指向仓库的目录联接，改内容直接落到仓库；
- 云端每天跑一次脚本：先把新技能收编进仓库，再拉取安装；
- 本地每 30 分钟跑一次：收编 + 补链接 + 提交推送。

## 快速开始

```bash
git clone <your-private-repo> ~/skill-sync
cp sync.env.example sync.env   # 改里面的路径
```

Windows：

```bat
tools\setup-local.bat https://github.com/you/your-repo.git "C:\...\.user_skills"
tools\sync-local.bat
schtasks /create /tn SkillSync /tr "%USERPROFILE%\skill-sync\tools\sync-local.bat" /sc minute /mo 30 /f
```

Linux / 云端：

```bash
bash tools/setup-cloud.sh
crontab -e   # 0 3 * * * bash ~/skill-sync/tools/setup-cloud.sh >> ~/skill-sync/sync.log 2>&1
```

## 目录

```
SKILL.md                 技能本体：架构、三个挂载点、约定、四条硬规则
references/pitfalls.md   十个实际踩过的坑（删不掉、改名重复、覆盖手改……）
tools/setup-cloud.sh     云端首次安装
tools/sync-cloud.sh      云端收尾提交推送
tools/adopt-skill.sh     把技能目录里仓库没有的技能收编进仓库
tools/setup-local.bat    本地首次安装（clone + 建联接）
tools/sync-local.bat     本地定时同步
tools/adopt-skill.bat    本地版收编
sync.env.example         路径配置模板
```

## 几条前提

- 仓库必须是**私有**的：技能里难免写到本机路径、账号习惯、内部域名。
- 同步的是**结论**，不是对话原文。聊天记录体积大、隐私重、复用价值低。
- 正式文档先在 `docs/` 写 Markdown，再发布到在线文档；只写在线文档等于把资产锁在一个账号里。

## License

MIT

