"""
数据库配置和连接
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings

# 创建数据库引擎
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_recycle=3600,
    echo=False
)

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建基础模型类
Base = declarative_base()


def get_db():
    """获取数据库会话"""
    import logging
    from sqlalchemy import text
    logging.debug("创建数据库会话...")
    db = SessionLocal()
    try:
        # 测试数据库连接
        db.execute(text("SELECT 1"))
        logging.debug("数据库连接正常")
        yield db
    except Exception as e:
        logging.error(f"数据库连接失败: {e}")
        import traceback
        logging.error(traceback.format_exc())
        db.rollback()
        raise
    finally:
        db.close()
        logging.debug("数据库会话已关闭")

