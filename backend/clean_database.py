"""
清理数据库中的测试数据
只删除数据，保留表结构
"""
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from app.database import SessionLocal
from app.entities.project import Project
from app.entities.chat_message import ChatMessage

def clean_database():
    """清理数据库中的所有测试数据"""
    db = SessionLocal()
    try:
        print("开始清理数据库...")
        total_deleted = 0
        
        # 清理新表
        try:
            deleted_messages = db.query(ChatMessage).delete()
            print(f"  删除了 {deleted_messages} 条聊天消息（chat_message表）")
            total_deleted += deleted_messages
        except Exception as e:
            print(f"  清理 chat_message 表时出错（可能表不存在）: {e}")
        
        try:
            deleted_projects = db.query(Project).delete()
            print(f"  删除了 {deleted_projects} 个项目（project表）")
            total_deleted += deleted_projects
        except Exception as e:
            print(f"  清理 project 表时出错（可能表不存在）: {e}")
        
        # 清理旧表（如果存在）
        try:
            from app.entities.chat_history import ChatHistory
            deleted_history = db.query(ChatHistory).delete()
            print(f"  删除了 {deleted_history} 条聊天历史（chat_history表）")
            total_deleted += deleted_history
        except Exception as e:
            print(f"  清理 chat_history 表时出错（可能表不存在）: {e}")
        
        try:
            from app.entities.app import App
            deleted_apps = db.query(App).delete()
            print(f"  删除了 {deleted_apps} 个应用（app表）")
            total_deleted += deleted_apps
        except Exception as e:
            print(f"  清理 app 表时出错（可能表不存在）: {e}")
        
        # 提交事务
        db.commit()
        print(f"✅ 数据库清理完成！共删除 {total_deleted} 条记录")
        
    except Exception as e:
        db.rollback()
        print(f"❌ 数据库清理失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()
    
    return True

if __name__ == "__main__":
    import sys
    # 如果通过脚本调用，自动确认
    if len(sys.argv) > 1 and sys.argv[1] == "--yes":
        clean_database()
    else:
        confirm = input("⚠️  确定要清理数据库中的所有数据吗？(yes/no): ")
        if confirm.lower() == "yes":
            clean_database()
        else:
            print("已取消清理操作")

