"""
代码生成结果模型
"""
from pydantic import BaseModel, Field


class MultiFileCodeResult(BaseModel):
    """多文件代码结果"""
    html_code: str = Field(default="", description="HTML 代码（index.html）")
    css_code: str = Field(default="", description="CSS 代码")
    js_code: str = Field(default="", description="JavaScript 代码")
    json_code: str = Field(default="", description="JSON 数据文件（如 papers.json）")
    detail_html_code: str = Field(default="", description="详情页 HTML 代码（detail.html，可选）")

