"""
聊天消息实体（原 ChatHistory，简化后移除用户相关字段）
"""
from sqlalchemy import Column, BigInteger, Text, String, DateTime, Integer, Index, ForeignKey
from sqlalchemy.sql import func
from app.database import Base


class ChatMessage(Base):
    """聊天消息实体类 - 用于存储用户与AI的对话记录"""
    __tablename__ = "chat_message"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    project_id = Column(BigInteger, ForeignKey("project.id"), nullable=False, comment="项目ID", index=True)
    message = Column(Text, nullable=False, comment="消息内容")
    message_type = Column(String(32), nullable=False, comment="消息类型：user/ai")
    created_at = Column(DateTime, nullable=False, server_default=func.now(), comment="创建时间", index=True)
    deleted_at = Column(DateTime, nullable=True, comment="删除时间（软删除）")
    
    # 复合索引
    __table_args__ = (
        Index("idx_project_id_created_at", "project_id", "created_at"),
    )

