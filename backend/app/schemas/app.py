"""
应用相关的 Pydantic 模型
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class AppAddRequest(BaseModel):
    """添加应用请求"""
    app_name: str = Field(..., alias="appName", description="应用名称")
    cover: Optional[str] = Field(None, description="应用封面")
    init_prompt: str = Field(..., alias="initPrompt", description="应用初始化的 prompt")
    code_gen_type: Optional[str] = Field(None, alias="codeGenType", description="代码生成类型")
    
    class Config:
        populate_by_name = True


class AppUpdateRequest(BaseModel):
    """更新应用请求"""
    app_name: Optional[str] = Field(None, alias="appName", description="应用名称")
    cover: Optional[str] = Field(None, description="应用封面")
    init_prompt: Optional[str] = Field(None, alias="initPrompt", description="应用初始化的 prompt")


class AppQueryRequest(BaseModel):
    """应用查询请求"""
    app_name: Optional[str] = Field(None, alias="appName", description="应用名称")
    user_id: Optional[int] = Field(None, alias="userId", description="用户ID")
    current: int = Field(1, ge=1, description="当前页")
    page_size: int = Field(10, ge=1, le=50, alias="pageSize", description="每页大小")


class AppCodeUpdateRequest(BaseModel):
    """更新应用代码请求"""
    code_content: str = Field(..., alias="codeContent", description="代码内容")


class AppVO(BaseModel):
    """应用视图对象"""
    id: int
    app_name: Optional[str] = Field(None, alias="appName")
    cover: Optional[str] = None
    init_prompt: Optional[str] = Field(None, alias="initPrompt")
    code_gen_type: Optional[str] = Field(None, alias="codeGenType")
    priority: int = 0
    user_id: int = Field(..., alias="userId")
    create_time: datetime = Field(..., alias="createTime")
    update_time: datetime = Field(..., alias="updateTime")
    user: Optional[dict] = None  # 关联的用户信息
    
    class Config:
        populate_by_name = True

