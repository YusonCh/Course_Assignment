"""
应用模型
"""
from sqlalchemy import Column, BigInteger, String, Text, Integer, DateTime, Index
from sqlalchemy.sql import func
from app.database import Base


class App(Base):
    """应用实体类"""
    __tablename__ = "app"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    app_name = Column("appName", String(256), nullable=True, comment="应用名称", index=True)
    cover = Column(String(512), nullable=True, comment="应用封面")
    init_prompt = Column("initPrompt", Text, nullable=True, comment="应用初始化的 prompt")
    code_gen_type = Column("codeGenType", String(64), nullable=True, comment="代码生成类型（枚举）")
    priority = Column(Integer, nullable=False, default=0, comment="优先级")
    user_id = Column("userId", BigInteger, nullable=False, comment="创建用户id", index=True)
    edit_time = Column("editTime", DateTime, nullable=False, server_default=func.now(), comment="编辑时间")
    create_time = Column("createTime", DateTime, nullable=False, server_default=func.now(), comment="创建时间")
    update_time = Column("updateTime", DateTime, nullable=False, server_default=func.now(), onupdate=func.now(), comment="更新时间")
    is_delete = Column("isDelete", Integer, nullable=False, default=0, comment="是否删除")

