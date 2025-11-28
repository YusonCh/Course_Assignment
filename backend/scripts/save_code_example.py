"""
示例：如何将写好的代码保存到本地存储

使用方法：
1. 直接运行此脚本：python scripts/save_code_example.py
2. 或者在代码中导入使用：from scripts.save_code_example import save_custom_code
"""

import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.saver import MultiFileCodeSaver
from app.ai.models import MultiFileCodeResult


def save_custom_code(
    app_id: int,
    html_code: str,
    css_code: str = "",
    js_code: str = "",
    json_code: str = ""
):
    """
    保存自定义代码到本地存储
    
    Args:
        app_id: 应用ID
        html_code: HTML 代码（必需）
        css_code: CSS 代码（可选）
        js_code: JavaScript 代码（可选）
        json_code: JSON 数据代码（可选）
    
    Returns:
        str: 保存目录的路径
    
    Example:
        save_dir = save_custom_code(
            app_id=1,
            html_code='<html><body><h1>Hello World</h1></body></html>',
            css_code='h1 { color: blue; }',
            js_code='console.log("Hello");'
        )
        print(f"代码已保存到: {save_dir}")
    """
    # 创建 MultiFileCodeResult 对象
    code_result = MultiFileCodeResult(
        html_code=html_code,
        css_code=css_code,
        js_code=js_code,
        json_code=json_code
    )
    
    # 保存到本地
    save_dir = MultiFileCodeSaver.save(code_result, app_id)
    
    return save_dir


def save_from_files(app_id: int, html_file: str, css_file: str = None, js_file: str = None, json_file: str = None):
    """
    从文件读取代码并保存到本地存储
    
    Args:
        app_id: 应用ID
        html_file: HTML 文件路径
        css_file: CSS 文件路径（可选）
        js_file: JavaScript 文件路径（可选）
        json_file: JSON 文件路径（可选）
    
    Returns:
        str: 保存目录的路径
    
    Example:
        save_dir = save_from_files(
            app_id=1,
            html_file='./my_code/index.html',
            css_file='./my_code/style.css',
            js_file='./my_code/script.js'
        )
    """
    # 读取 HTML 文件
    html_code = Path(html_file).read_text(encoding="utf-8")
    
    # 读取 CSS 文件（如果提供）
    css_code = ""
    if css_file and Path(css_file).exists():
        css_code = Path(css_file).read_text(encoding="utf-8")
    
    # 读取 JS 文件（如果提供）
    js_code = ""
    if js_file and Path(js_file).exists():
        js_code = Path(js_file).read_text(encoding="utf-8")
    
    # 读取 JSON 文件（如果提供）
    json_code = ""
    if json_file and Path(json_file).exists():
        json_code = Path(json_file).read_text(encoding="utf-8")
    
    # 保存代码
    return save_custom_code(app_id, html_code, css_code, js_code, json_code)


if __name__ == "__main__":
    # 示例 1: 直接保存代码字符串
    print("示例 1: 保存代码字符串")
    html = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>我的网页</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <h1>欢迎来到我的网站</h1>
    <p>这是一个示例网页</p>
    <script src="script.js"></script>
</body>
</html>
"""
    
    css = """
h1 {
    color: #1890ff;
    text-align: center;
}

p {
    font-size: 16px;
    line-height: 1.6;
}
"""
    
    js = """
console.log('页面加载完成');
"""
    
    save_dir = save_custom_code(
        app_id=999,  # 使用一个测试 ID
        html_code=html,
        css_code=css,
        js_code=js
    )
    print(f"✅ 代码已保存到: {save_dir}")
    
    # 示例 2: 从文件读取并保存（需要文件存在）
    # print("\n示例 2: 从文件读取并保存")
    # if Path("./my_code/index.html").exists():
    #     save_dir = save_from_files(
    #         app_id=999,
    #         html_file="./my_code/index.html",
    #         css_file="./my_code/style.css",
    #         js_file="./my_code/script.js"
    #     )
    #     print(f"✅ 代码已从文件保存到: {save_dir}")
    # else:
    #     print("⚠️ 示例文件不存在，跳过文件读取示例")

