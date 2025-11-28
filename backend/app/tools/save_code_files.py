"""
保存代码文件工具 - 供 Agent 直接调用
批量保存 HTML、CSS、JS、JSON 文件
"""
from typing import Dict
from app.tools.write_file import write_file
from app.common.exception import BusinessException, ErrorCode

# 使用标准库 logging，兼容没有 loguru 的环境
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)


def save_code_files(
    app_id: int,
    html_code: str,
    css_code: str = "",
    js_code: str = "",
    json_code: str = ""
) -> Dict[str, bool]:
    """
    保存标准的代码文件工具函数（index.html, style.css, script.js）
    
    Args:
        app_id: 应用ID
        html_code: HTML 代码（必需）
        css_code: CSS 代码（可选）
        js_code: JavaScript 代码（可选）
        json_code: JSON 数据代码（可选）
        
    Returns:
        Dict[str, bool]: 每个文件的保存结果
        
    Raises:
        BusinessException: 如果所有代码都为空
        
    Example:
        results = save_code_files(
            app_id=1,
            html_code="<html>...</html>",
            css_code="h1 { color: red; }",
            js_code="console.log('hello');"
        )
    """
    # 允许 html_code 为空（如果调用者单独处理文件保存）
    # 但如果没有 html_code，至少要有一个其他文件
    if not html_code and not css_code and not js_code and not json_code:
        raise BusinessException(
            ErrorCode.PARAMS_ERROR,
            "至少需要提供一个代码文件（HTML、CSS、JS 或 JSON）"
        )
    
    results = {}
    
    # 保存 HTML
    if html_code:
        results["index.html"] = write_file(app_id, "index.html", html_code)
    
    # 保存 CSS（如果提供）
    if css_code:
        results["style.css"] = write_file(app_id, "style.css", css_code)
    
    # 保存 JavaScript（如果提供）
    if js_code:
        results["script.js"] = write_file(app_id, "script.js", js_code)
    
    # 保存 JSON（如果提供）
    if json_code:
        results["papers.json"] = write_file(app_id, "papers.json", json_code)
    
    logger.info(f"代码文件保存完成: {results}")
    return results

