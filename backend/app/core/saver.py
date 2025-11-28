"""
代码保存器 - 使用 FileManager 进行文件操作
"""
import os
import json
import asyncio
from pathlib import Path
from app.core.models import MultiFileCodeResult
from app.common.exception import BusinessException, ErrorCode
from app.services.arxiv_service import ArxivService
from app.core.file_manager import FileManager

# 使用标准库 logging，兼容没有 loguru 的环境
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)


class MultiFileCodeSaver:
    """多文件代码保存器 - 使用 FileManager 进行文件操作"""
    
    @staticmethod
    def generate_default_detail_html() -> str:
        """生成默认的 detail.html 文件（当 LLM 没有生成时使用）"""
        return """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Paper Detail - arXiv CS Daily</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <header class="header">
        <div class="container">
            <div class="header-content">
                <h1 class="logo"><a href="index.html" style="text-decoration: none; color: inherit;">arXiv CS Daily</a></h1>
                <div class="header-actions">
                    <a href="index.html" class="nav-back">← Back to List</a>
                </div>
            </div>
        </div>
    </header>

    <main class="main detail-main">
        <div class="container">
            <div id="loading" class="loading">Loading paper details...</div>
            <div id="errorMessage" class="error-message" style="display: none;">
                Failed to load paper details.
            </div>
            
            <article id="paperDetail" class="paper-detail">
                <!-- Paper detail will be loaded here -->
            </article>
        </div>
    </main>

    <footer class="footer">
        <div class="container">
            <p>&copy; 2025 arXiv CS Daily. All rights reserved.</p>
        </div>
    </footer>

    <script src="script.js"></script>
</body>
</html>"""
    
    @staticmethod
    def save(code_result: MultiFileCodeResult, app_id: int) -> str:
        """
        保存多文件代码
        
        使用 FileManager 进行文件操作，保持向后兼容性
        
        Args:
            code_result: 多文件代码结果
            app_id: 应用ID
            
        Returns:
            str: 保存目录的绝对路径
        """
        # 验证代码（至少要有 index.html 或 detail.html）
        html_code = code_result.html_code or ""
        detail_html_code = getattr(code_result, 'detail_html_code', '') or ""
        if not html_code and not detail_html_code:
            # 记录调试信息
            logger.error(f"代码解析结果: html_code长度={len(html_code)}, detail_html_code长度={len(detail_html_code)}")
            logger.error(f"代码解析结果对象: {code_result}")
            raise BusinessException(ErrorCode.SYSTEM_ERROR, "HTML 代码不能为空（未找到 index.html 或 detail.html）")
        
        # 使用 FileManager 进行文件操作
        fm = FileManager(app_id=app_id)
        
        # 保存主 HTML 文件（index.html）
        if html_code:
            fm.write_file("index.html", html_code)
            logger.info("已保存 index.html 文件")
        
        # 保存 CSS 文件
        if code_result.css_code:
            fm.write_file("style.css", code_result.css_code)
            logger.info("已保存 style.css 文件")
        
        # 保存 JavaScript 文件
        if code_result.js_code:
            fm.write_file("script.js", code_result.js_code)
            logger.info("已保存 script.js 文件")
        
        # 保存 JSON 文件（如果有）
        if code_result.json_code:
            fm.write_file("papers.json", code_result.json_code)
            logger.info("已保存 papers.json 文件")
        
        # 如果存在 detail.html，单独保存
        detail_html_code = getattr(code_result, 'detail_html_code', '') or ""
        
        # 检查是否需要自动生成 detail.html
        # 如果 script.js 或 index.html 中引用了 detail.html，但解析结果中没有，自动生成
        needs_detail_page = False
        if not detail_html_code:
            # 检查 script.js 中是否有 detail.html 相关逻辑
            js_code_lower = (code_result.js_code or "").lower()
            html_code_lower = (html_code or "").lower()
            
            # 检查条件：
            # 1. script.js 中包含 detail.html 检查或详情页加载逻辑
            # 2. index.html 或 script.js 中包含指向 detail.html 的链接
            has_detail_logic = any(keyword in js_code_lower for keyword in [
                'detail.html', 'isdetailpage', 'loadpaperdetail', 'displaypaperdetail',
                'location.pathname.includes(\'detail', 'pathname.includes("detail'
            ])
            has_detail_link = 'detail.html' in html_code_lower or 'detail.html' in js_code_lower
            
            if has_detail_logic or has_detail_link:
                needs_detail_page = True
                logger.warning(f"检测到代码中引用了 detail.html，但解析结果中没有 detail.html，将自动生成基础版本")
        
        if detail_html_code:
            fm.write_file("detail.html", detail_html_code)
            logger.info("已保存 detail.html 文件")
        elif needs_detail_page:
            # 自动生成基础的 detail.html
            auto_detail_html = MultiFileCodeSaver.generate_default_detail_html()
            fm.write_file("detail.html", auto_detail_html)
            logger.info("已自动生成并保存 detail.html 文件（基础版本）")
        
        # 检查是否需要获取真实的 arXiv 数据
        # 如果 HTML 或 JS 代码中包含 "arxiv" 或 "论文" 等关键词，尝试获取真实数据
        content_lower = (code_result.html_code + (code_result.js_code or "")).lower()
        is_arxiv_related = any(keyword in content_lower for keyword in ['arxiv', '论文', 'paper', 'cs.ai', 'cs.cv'])
        
        # 如果是 arXiv 相关项目，尝试获取真实数据并更新 papers.json
        if is_arxiv_related:
            try:
                # 使用 asyncio.run() 在新的事件循环中获取数据
                # 如果已经在异步上下文中，这可能会失败，所以捕获异常
                try:
                    papers = asyncio.run(
                        ArxivService.fetch_papers(category="cs.*", max_results=30)
                    )
                except RuntimeError:
                    # 如果已经有事件循环在运行，创建一个新的事件循环
                    import threading
                    papers_result = []
                    
                    def fetch_in_new_loop():
                        new_loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(new_loop)
                        try:
                            result = new_loop.run_until_complete(
                                ArxivService.fetch_papers(category="cs.*", max_results=30)
                            )
                            papers_result.extend(result if result else [])
                        finally:
                            new_loop.close()
                    
                    thread = threading.Thread(target=fetch_in_new_loop)
                    thread.start()
                    thread.join(timeout=10)  # 最多等待10秒
                    papers = papers_result
                
                if papers:
                    # 转换为前端需要的格式
                    papers_data = {
                        "papers": papers
                    }
                    # 使用 FileManager 写入 JSON 文件
                    fm.write_json("papers.json", papers_data)
                    logger.info(f"已自动获取并更新真实 arXiv 数据到 papers.json，共 {len(papers)} 篇论文")
                else:
                    logger.warning("未能获取 arXiv 数据，保留原有 JSON 文件")
            except Exception as e:
                logger.warning(f"获取真实 arXiv 数据失败: {e}，保留原有 JSON 文件或使用生成的 JSON")
                # 继续执行，不影响代码保存
        
        # 返回保存目录路径
        return fm.get_app_directory()

