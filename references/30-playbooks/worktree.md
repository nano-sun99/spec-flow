# Playbook: 工作区与锁

> **示例非必须**：独立 worktree 与锁键以 [10-stages](../10-stages.md) §三 与 L0-1 为准。

- **适用**：任何仓内写入（设计稿/spec/实现）；认领、撞锁、接管与放锁。

## 一、参考走法

1. **对表远端与基线**：`git fetch origin --prune` 核状态；主检出有未提交改动按 [10-stages](../10-stages.md) §三停手询问（禁盲目全局 `git stash`）；
   - 按项目档案 `delivery` 拓扑取远端开发基线（`none`/`mainline` 为 `origin/<main>`，`three-tier` 为 `origin/<集成>`，`staging` 为 `origin/staging`），不用落后本地分支。
2. **建 worktree 与环境预热**：先按 [10-stages](../10-stages.md) §三定 `<wt根>`（宿主强制目录如 `~/.codex/worktrees/` > 项目 `AGENTS.md` 块外 `- 工作树根：` > 默认 `<项目根>/.worktrees/`），再执行 `git worktree add <wt根>/<目录> -b <分支> <远端基线>`；开成 = 无人做，被拒 = 已有锁。
   - 落点 `<项目根>/.worktrees/` 时，建区前核 `.gitignore`（不想动仓文件则写 `.git/info/exclude`）已忽略 `.worktrees/`，严禁提交嵌套仓库；若 `pytest`/IDE 索引/Docker 上下文等不跳过点目录，按需补排除。
   - 按需预热 `.gitignore` 本地运行环境（同步 `.env*`/`.worktreeinclude`、复用或安装依赖，如 macOS 用 `cp -cR` 克隆 `node_modules` 或跑仓内安装命令）；`.gitignore` 运行依赖不计入独占写入路径、严禁提交。
3. **进区跑 `pwd`**：编辑路径不跟 shell cwd 走，防误改主仓（快信号：新符号搜不到或 worktree `git status` 空）。
4. **干活与放锁**：改稿/实现/测试/文档检查均在区完成，不改他区引用；收尾 `git fetch` 核已合后 `git worktree remove` + `git branch -d`（未提交不强删）。

## 二、撞锁、接管与命名

- **撞锁**：`already exists` 查 `git worktree list`——仍在则沟通等/让，**不双写**；目录已删则 `git worktree prune`，获新 D0 `takeover` 后 `git worktree add <wt根>/issue-<N> issue/<N>`（无 `-b`）续做。
- **危险删除须明示（L0-1）**：`git branch -D`（含 squash `-d` 拒删）、`git worktree add --force`、删未提交区、force push 均不自执行。
- **命名**：锁键与完整分支命名见 `10-stages` §三（目录名将 `/` 换 `-`；纯设计用 `design/`，不占 `issue/<N>`）。

## 三、常见坑与指针

- **坑**：拿 `open` 当未认领双写；主仓直改、见脏主仓继续叠改或全局 `git stash` 吸走他会话改动；未忽略 `.worktrees/` 误提交或在项目同级散建 `<仓库>-wt-*`；设计期占 `issue/<N>`；误以为跨机共享锁；提前或不放锁。
- **指针**：[10-stages](../10-stages.md) §三、D0（[20-decisions](../20-decisions.md)）、[15-records](../15-records.md) §二/§四、L0-1（[00-constitution](../00-constitution.md)）。
