#!/bin/bash

# 清理脚本 - 清理数据库和生成的文件

echo "🧹 开始清理测试数据和生成的文件..."
echo ""

# 1. 清理数据库
echo "1. 清理数据库..."
cd backend
poetry run python clean_database.py --yes

if [ $? -eq 0 ]; then
    echo "✅ 数据库清理完成"
else
    echo "❌ 数据库清理失败"
fi
echo ""

# 2. 清理生成的网站文件
echo "2. 清理生成的网站文件..."
cd ..
if [ -d "tmp/code_output" ]; then
    COUNT=$(find tmp/code_output -mindepth 1 -maxdepth 1 -type d 2>/dev/null | wc -l)
    SIZE=$(du -sh tmp/code_output 2>/dev/null | cut -f1)
    echo "  找到 $COUNT 个生成的网站目录，总大小: $SIZE"
    
    rm -rf tmp/code_output/*
    echo "✅ 已删除所有生成的网站文件"
else
    echo "⚠️  tmp/code_output 目录不存在，跳过"
fi
echo ""

# 3. 清理其他临时文件
echo "3. 清理其他临时文件..."
# 清理 Python 缓存
find . -type d -name "__pycache__" -exec rm -r {} + 2>/dev/null
find . -type f -name "*.pyc" -delete 2>/dev/null
echo "✅ 已清理 Python 缓存文件"
echo ""

echo "🎉 清理完成！"
echo ""
echo "清理内容："
echo "  ✅ 数据库：已删除所有项目、聊天消息和应用记录"
echo "  ✅ 生成文件：已删除所有生成的网站文件（tmp/code_output）"
echo "  ✅ 缓存文件：已清理 Python 缓存"

