"""
聊天消息相关的 Pydantic 模型（简化版，移除用户相关字段）
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class ChatMessageQueryRequest(BaseModel):
    """聊天消息查询请求"""
    project_id: int = Field(..., alias="projectId", description="项目ID")
    current: int = Field(1, ge=1, description="当前页")
    page_size: int = Field(10, ge=1, le=50, alias="pageSize", description="每页大小")
    
    class Config:
        populate_by_name = True


class ChatMessageVO(BaseModel):
    """聊天消息视图对象"""
    id: int
    project_id: int = Field(..., alias="projectId")
    message: str
    message_type: str = Field(..., alias="messageType")
    created_at: datetime = Field(..., alias="createdAt")
    
    class Config:
        populate_by_name = True

