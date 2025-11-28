"""
项目相关的 Pydantic 模型（简化版，移除用户相关字段）
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class ProjectCreateRequest(BaseModel):
    """创建项目请求"""
    name: str = Field(..., description="项目名称")
    description: Optional[str] = Field(None, description="项目描述")
    init_prompt: str = Field(..., alias="initPrompt", description="初始提示词")
    code_gen_type: Optional[str] = Field("multi_file", alias="codeGenType", description="代码生成类型")
    
    class Config:
        populate_by_name = True


class ProjectUpdateRequest(BaseModel):
    """更新项目请求"""
    name: Optional[str] = Field(None, description="项目名称")
    description: Optional[str] = Field(None, description="项目描述")
    init_prompt: Optional[str] = Field(None, alias="initPrompt", description="初始提示词")
    
    class Config:
        populate_by_name = True


class ProjectQueryRequest(BaseModel):
    """项目查询请求"""
    name: Optional[str] = Field(None, alias="name", description="项目名称（模糊搜索）")
    current: int = Field(1, ge=1, description="当前页")
    page_size: int = Field(10, ge=1, le=50, alias="pageSize", description="每页大小")
    
    class Config:
        populate_by_name = True


class ProjectCodeUpdateRequest(BaseModel):
    """更新项目代码请求"""
    code_content: str = Field(..., alias="codeContent", description="代码内容")
    
    class Config:
        populate_by_name = True


class ProjectVO(BaseModel):
    """项目视图对象"""
    id: int
    name: str
    description: Optional[str] = None
    init_prompt: str = Field(..., alias="initPrompt")
    code_gen_type: str = Field(..., alias="codeGenType")
    preview_path: Optional[str] = Field(None, alias="previewPath")
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")
    
    class Config:
        populate_by_name = True

