"""
项目实体（原 App，简化后移除用户相关字段）
"""
from sqlalchemy import Column, BigInteger, String, Text, DateTime, Integer
from sqlalchemy.sql import func
from app.database import Base


class Project(Base):
    """项目实体类 - 用于存储生成网页项目的信息"""
    __tablename__ = "project"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    name = Column(String(256), nullable=False, comment="项目名称", index=True)
    description = Column(Text, nullable=True, comment="项目描述")
    init_prompt = Column(Text, nullable=False, comment="初始提示词")
    code_gen_type = Column(String(64), nullable=False, default="multi_file", comment="代码生成类型")
    preview_path = Column(String(512), nullable=True, comment="预览路径")
    created_at = Column(DateTime, nullable=False, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now(), comment="更新时间")
    deleted_at = Column(DateTime, nullable=True, comment="删除时间（软删除）")

