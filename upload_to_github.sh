#!/bin/bash

# GitHub 上传脚本
# 使用方法: ./upload_to_github.sh

set -e

echo "=== GitHub 上传准备 ==="

# 检查 .env 文件是否会被提交
if git ls-files | grep -q "\.env$"; then
    echo "❌ 错误: .env 文件将被提交！请检查 .gitignore"
    exit 1
fi

echo "✅ .env 文件已被正确忽略"

# 检查是否有未提交的更改
if [ -n "$(git status --porcelain)" ]; then
    echo "📝 发现未提交的更改"
    git status --short
    echo ""
    read -p "是否继续提交？(y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# 添加所有文件
echo "📦 添加文件到 Git..."
git add .

# 提交
echo "💾 提交更改..."
git commit -m "Initial commit: Zero-Code Application Generator

- Backend: FastAPI with AI code generation
- Frontend: Vue 3 + TypeScript
- Features: Natural language to website generation
- Integration: arXiv API for paper browsing websites"

# 设置远程仓库
echo "🔗 设置远程仓库..."
git remote add origin https://github.com/YusonCh/Course_Assignment.git 2>/dev/null || \
git remote set-url origin https://github.com/YusonCh/Course_Assignment.git

# 推送到 GitHub
echo "🚀 推送到 GitHub..."
git branch -M main
git push -u origin main

echo ""
echo "✅ 上传完成！"
echo "📖 访问: https://github.com/YusonCh/Course_Assignment"

