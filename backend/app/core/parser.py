"""
代码解析器
"""
import re
from app.core.models import MultiFileCodeResult


class MultiFileCodeParser:
    """多文件代码解析器"""
    
    @staticmethod
    def parse(content: str) -> MultiFileCodeResult:
        """解析多文件代码内容"""
        # 提取 HTML 代码（支持多种格式）
        # 1. 匹配 ```html:index（新格式，主页面）
        html_index_pattern = r"```html:index\s*\n(.*?)```"
        # 2. 匹配 ```html:detail（新格式，详情页）
        html_detail_pattern = r"```html:detail\s*\n(.*?)```"
        # 3. 匹配普通的 ```html（旧格式，向后兼容）
        html_pattern = r"```html\s*\n(.*?)```"
        
        css_pattern = r"```css\s*\n(.*?)```"
        js_pattern = r"```javascript\s*\n(.*?)```|```js\s*\n(.*?)```"
        json_pattern = r"```json\s*\n(.*?)```"
        
        # 提取所有 HTML 代码块
        html_index_match = re.search(html_index_pattern, content, re.DOTALL | re.IGNORECASE)
        html_detail_match = re.search(html_detail_pattern, content, re.DOTALL | re.IGNORECASE)
        html_match = re.search(html_pattern, content, re.DOTALL | re.IGNORECASE)
        
        css_match = re.search(css_pattern, content, re.DOTALL | re.IGNORECASE)
        js_match = re.search(js_pattern, content, re.DOTALL | re.IGNORECASE)
        json_match = re.search(json_pattern, content, re.DOTALL | re.IGNORECASE)
        
        # 优先使用 html:index，否则使用普通的 html（作为 index.html）
        html_code = ""
        if html_index_match:
            html_code = html_index_match.group(1).strip()
        elif html_match:
            html_code = html_match.group(1).strip()
        
        # 提取 detail.html（如果存在）
        detail_html_code = ""
        if html_detail_match:
            detail_html_code = html_detail_match.group(1).strip()
        
        css_code = css_match.group(1).strip() if css_match else ""
        
        # 处理 JavaScript 代码（可能有 javascript 或 js 两种格式）
        js_code = ""
        if js_match:
            if js_match.group(1):
                js_code = js_match.group(1).strip()
            elif js_match.lastindex and js_match.lastindex > 1 and js_match.group(2):
                js_code = js_match.group(2).strip()
        
        # 提取 JSON 代码
        json_code = json_match.group(1).strip() if json_match else ""
        
        return MultiFileCodeResult(
            html_code=html_code,
            css_code=css_code,
            js_code=js_code,
            json_code=json_code,
            detail_html_code=detail_html_code
        )

