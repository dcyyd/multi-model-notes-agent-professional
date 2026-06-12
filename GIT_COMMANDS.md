# =========================================================
# Multi Model Notes Agent · Professional Edition
# Git 提交与推送命令速查
# =========================================================
# 适用：Windows PowerShell / macOS / Linux
# 前置：已安装 Git ≥ 2.30；已在 GitHub/GitLab/Gitee 创建空仓库
# =========================================================

# =========================================================
# 一、首次上传（仓库还没初始化）
# =========================================================

# 1. 打开项目根目录
cd "c:\Users\Administrator\Desktop\multi-model-notes-agent-professional"

# 2. 初始化本地仓库
git init

# 3. 配置当前仓库的本地身份（可选；如已配置全局 user.name / user.email 可跳过）
git config user.name  "Your Name"
git config user.email "your.email@example.com"

# 4. 设置默认分支为 main
git symbolic-ref HEAD refs/heads/main

# 5. 确认 .gitignore / .gitattributes 已就位
#    （本项目已提供，详见仓库根目录）
#    Windows 上查看隐藏文件：dir /a
#    PowerShell：Get-ChildItem -Force
ls -Force .gitignore .gitattributes

# 6. 查看将要被纳入版本控制的文件清单（建议先核对）
git status

# 7. 把全部受控文件加入暂存区
git add .

# 8. 第一次提交
git commit -m "feat: initial commit - Multi Model Notes Agent Professional Edition v2.0.0"

# 9. 添加远程仓库地址（替换为你的仓库 URL）
#    GitHub 示例：
git remote add origin https://github.com/<your-account>/multi-model-notes-agent-professional.git
#    Gitee 示例：
# git remote add origin https://gitee.com/<your-account>/multi-model-notes-agent-professional.git
#    GitLab 示例：
# git remote add origin https://gitlab.com/<your-account>/multi-model-notes-agent-professional.git

# 10. 推送到远程 main 分支，并设置上游
git push -u origin main

# 11. 验证
git remote -v
git log --oneline -5


# =========================================================
# 二、后续日常推送（已存在本地 + 远程仓库）
# =========================================================

# 1. 拉取远程最新代码（如多人协作）
git pull --rebase origin main

# 2. 查看变更
git status
git diff

# 3. 按模块加入暂存区
#    仅提交后端：
# git add backend/
#    仅提交前端：
# git add frontend/
#    仅提交文档：
# git add docs/
#    提交全部：
git add .

# 4. 提交（遵循 Conventional Commits 规范）
git commit -m "feat(rag): 增加检索来源折叠交互与背景不透明修复"
# git commit -m "fix(editor): 修复 ShallowRef 类型上访问 state 的 TS 错误"
# git commit -m "docs(readme): 重写为专业化、现代化版本"

# 5. 推送到远程
git push origin main

# 6. 推送标签（发布版本时）
git tag -a v2.0.0 -m "Release v2.0.0 - Professional Edition"
git push origin v2.0.0
# 一次性推送所有标签：
# git push origin --tags


# =========================================================
# 三、SSH 方式（推荐：免每次输入密码）
# =========================================================

# 1. 生成 SSH 密钥（已有可跳过）
ssh-keygen -t ed25519 -C "your.email@example.com"
# Windows 默认路径：C:\Users\<you>\.ssh\id_ed25519
# macOS / Linux 默认路径：~/.ssh/id_ed25519

# 2. 启动 ssh-agent 并添加密钥
# Windows PowerShell：
#   Get-Service ssh-agent | Set-Service -StartupType Manual
#   Start-Service ssh-agent
#   ssh-add $env:USERPROFILE\.ssh\id_ed25519
# macOS / Linux：
#   eval "$(ssh-agent -s)"
#   ssh-add ~/.ssh/id_ed25519

# 3. 复制公钥（公钥字符串以 ssh-ed25519 开头）
# Windows：
#   Get-Content $env:USERPROFILE\.ssh\id_ed25519.pub | Set-Clipboard
# macOS：
#   pbcopy < ~/.ssh/id_ed25519.pub
# Linux：
#   cat ~/.ssh/id_ed25519.pub

# 4. 在 GitHub / GitLab / Gitee 添加公钥：Settings → SSH Keys

# 5. 测试连通性
ssh -T git@github.com
# 期望输出：Hi <your-account>! You've successfully authenticated...

# 6. 修改远程地址为 SSH 形式（如之前用的是 HTTPS）
git remote set-url origin git@github.com:<your-account>/multi-model-notes-agent-professional.git
# 验证：
git remote -v


# =========================================================
# 四、常见问题
# =========================================================

# 1. 推送时提示 "Support for password authentication was removed"
#    → 远程仓库不再支持 HTTPS 密码认证，请改用 SSH 或 Personal Access Token
#    GitHub: Settings → Developer settings → Personal access tokens → Generate new token (classic)
#    推送时用户名填 token，密码也填 token

# 2. 推送时提示 "Updates were rejected because the remote contains work that you do not have"
#    → 远程仓库已有提交，先拉取再推送：
git pull --rebase origin main
git push origin main

# 3. 不慎把 .env / node_modules / .venv 推上去了
#    立即从 Git 历史中移除（不会影响磁盘文件，但会让历史体积变大）：
# Windows PowerShell：
#   git rm --cached -r backend/.env
#   git rm --cached -r backend/.venv
#   git rm --cached -r frontend/node_modules
#   git commit -m "chore: remove sensitive files from history"
#   git push origin main
#    ⚠️ 已推上远程的 .env 视同已泄露，请立刻在对应服务后台 rotate 该密钥

# 4. 切换默认分支名 main / master
#    旧仓库可能默认 master，可改名为 main：
# git branch -M main

# 5. 设置代理（如在公司内网）
# git config --global http.proxy  http://127.0.0.1:7890
# git config --global https.proxy http://127.0.0.1:7890
# 取消：
# git config --global --unset http.proxy
# git config --global --unset https.proxy

# 6. 推送大文件
#    仓库提供 backend/data/chroma、backend/data/uploads 等大文件目录已在 .gitignore 中排除
#    如确需用 Git 管理大文件，请改用 Git LFS：
# git lfs install
# git lfs track "*.pdf"
# git lfs track "backend/data/chroma/**"
# git add .gitattributes
