"""
对话历史模型
"""
from sqlalchemy import Column, BigInteger, Text, String, DateTime, Integer, Index
from sqlalchemy.sql import func
from app.database import Base


class ChatHistory(Base):
    """对话历史实体类"""
    __tablename__ = "chat_history"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    message = Column(Text, nullable=False, comment="消息")
    message_type = Column("messageType", String(32), nullable=False, comment="user/ai")
    app_id = Column("appId", BigInteger, nullable=False, comment="应用id", index=True)
    user_id = Column("userId", BigInteger, nullable=False, comment="创建用户id")
    create_time = Column("createTime", DateTime, nullable=False, server_default=func.now(), comment="创建时间", index=True)
    update_time = Column("updateTime", DateTime, nullable=False, server_default=func.now(), onupdate=func.now(), comment="更新时间")
    is_delete = Column("isDelete", Integer, nullable=False, default=0, comment="是否删除")
    
    # 复合索引
    __table_args__ = (
        Index("idx_appId_createTime", "appId", "createTime"),
    )

