"""
聊天历史相关的 Pydantic 模型
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class ChatHistoryQueryRequest(BaseModel):
    """聊天历史查询请求"""
    app_id: int = Field(..., alias="appId", description="应用ID")
    current: int = Field(1, ge=1, description="当前页")
    page_size: int = Field(10, ge=1, le=50, alias="pageSize", description="每页大小")


class ChatHistoryVO(BaseModel):
    """聊天历史视图对象"""
    id: int
    message: str
    message_type: str = Field(..., alias="messageType")
    app_id: int = Field(..., alias="appId")
    user_id: int = Field(..., alias="userId")
    create_time: datetime = Field(..., alias="createTime")
    
    class Config:
        populate_by_name = True

