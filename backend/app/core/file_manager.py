"""
本地文件管理工具类

提供统一的文件操作接口，方便 LLM 直接调用。
所有文件操作都基于 code_output_root_dir 配置的根目录。

使用示例：
    from app.core.file_manager import FileManager
    
    # 初始化文件管理器（针对特定应用）
    fm = FileManager(app_id=1)
    
    # 写入文件
    fm.write_file("index.html", "<html>...</html>")
    
    # 读取文件
    content = fm.read_file("index.html")
    
    # 列出所有文件
    files = fm.list_files()
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Union

from app.config import settings
from app.common.exception import BusinessException, ErrorCode

# 使用标准库 logging，兼容没有 loguru 的环境
try:
    from loguru import logger
except ImportError:
    logger = logging.getLogger(__name__)


class FileManager:
    """
    本地文件管理工具类
    
    提供统一的文件操作接口，所有操作都限制在应用目录内。
    支持 HTML、CSS、JavaScript、JSON 等文件的读写操作。
    
    Attributes:
        app_id: 应用ID，用于确定文件存储目录
        base_dir: 基础存储目录（从配置读取）
        app_dir: 应用专属目录（base_dir/multi_file_{app_id}）
    """
    
    def __init__(self, app_id: int):
        """
        初始化文件管理器
        
        Args:
            app_id: 应用ID，将创建 multi_file_{app_id} 目录
        """
        self.app_id = app_id
        self.base_dir = Path(settings.code_output_root_dir).resolve()
        self.app_dir = self.base_dir / f"multi_file_{app_id}"
        
        # 确保应用目录存在
        self.app_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"FileManager 初始化: app_id={app_id}, app_dir={self.app_dir}")
    
    def _validate_path(self, file_path: Union[str, Path]) -> Path:
        """
        验证文件路径，确保在应用目录内（防止路径遍历攻击）
        
        Args:
            file_path: 相对路径或文件名
            
        Returns:
            Path: 绝对路径
            
        Raises:
            BusinessException: 如果路径不安全
        """
        # 转换为 Path 对象
        if isinstance(file_path, str):
            file_path = Path(file_path)
        
        # 解析完整路径
        full_path = (self.app_dir / file_path).resolve()
        
        # 安全检查：确保路径在应用目录内
        try:
            # 使用 realpath 处理符号链接
            full_path_real = full_path.resolve(strict=False)
            app_dir_real = self.app_dir.resolve()
            
            # 检查是否是应用目录的子目录
            if not str(full_path_real).startswith(str(app_dir_real)):
                raise BusinessException(
                    ErrorCode.PARAMS_ERROR,
                    f"不安全路径: {file_path}，不允许访问应用目录外的文件"
                )
        except Exception as e:
            if isinstance(e, BusinessException):
                raise
            raise BusinessException(
                ErrorCode.PARAMS_ERROR,
                f"无效路径: {file_path}"
            )
        
        return full_path
    
    def write_file(
        self, 
        file_path: str, 
        content: str, 
        encoding: str = "utf-8",
        create_dir: bool = True
    ) -> bool:
        """
        写入文件
        
        Args:
            file_path: 相对于应用目录的文件路径，例如 "index.html" 或 "subdir/file.js"
            content: 文件内容（字符串）
            encoding: 文件编码，默认 utf-8
            create_dir: 如果目录不存在是否创建，默认 True
            
        Returns:
            bool: 是否写入成功
            
        Example:
            fm.write_file("index.html", "<html><body>Hello</body></html>")
            fm.write_file("css/style.css", "h1 { color: red; }")
        """
        try:
            full_path = self._validate_path(file_path)
            
            # 如果需要，创建父目录
            if create_dir:
                full_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 写入文件
            full_path.write_text(content, encoding=encoding)
            logger.info(f"文件已写入: {full_path}")
            return True
            
        except Exception as e:
            logger.error(f"写入文件失败: {file_path}, 错误: {e}")
            raise BusinessException(
                ErrorCode.SYSTEM_ERROR,
                f"写入文件失败: {file_path}, 错误: {str(e)}"
            )
    
    def read_file(
        self, 
        file_path: str, 
        encoding: str = "utf-8",
        default: Optional[str] = None
    ) -> Optional[str]:
        """
        读取文件内容
        
        Args:
            file_path: 相对于应用目录的文件路径
            encoding: 文件编码，默认 utf-8
            default: 如果文件不存在，返回的默认值，默认 None
            
        Returns:
            str: 文件内容，如果文件不存在且提供了 default 则返回 default
            
        Example:
            content = fm.read_file("index.html")
            css = fm.read_file("style.css", default="")
        """
        try:
            full_path = self._validate_path(file_path)
            
            if not full_path.exists():
                if default is not None:
                    return default
                raise BusinessException(
                    ErrorCode.NOT_FOUND,
                    f"文件不存在: {file_path}"
                )
            
            if not full_path.is_file():
                raise BusinessException(
                    ErrorCode.PARAMS_ERROR,
                    f"路径不是文件: {file_path}"
                )
            
            content = full_path.read_text(encoding=encoding)
            logger.debug(f"文件已读取: {full_path}, 长度: {len(content)}")
            return content
            
        except BusinessException:
            raise
        except Exception as e:
            logger.error(f"读取文件失败: {file_path}, 错误: {e}")
            raise BusinessException(
                ErrorCode.SYSTEM_ERROR,
                f"读取文件失败: {file_path}, 错误: {str(e)}"
            )
    
    def delete_file(self, file_path: str) -> bool:
        """
        删除文件
        
        Args:
            file_path: 相对于应用目录的文件路径
            
        Returns:
            bool: 是否删除成功
            
        Example:
            fm.delete_file("old_file.html")
        """
        try:
            full_path = self._validate_path(file_path)
            
            if not full_path.exists():
                logger.warning(f"文件不存在，无法删除: {file_path}")
                return False
            
            if not full_path.is_file():
                raise BusinessException(
                    ErrorCode.PARAMS_ERROR,
                    f"路径不是文件: {file_path}"
                )
            
            full_path.unlink()
            logger.info(f"文件已删除: {full_path}")
            return True
            
        except BusinessException:
            raise
        except Exception as e:
            logger.error(f"删除文件失败: {file_path}, 错误: {e}")
            raise BusinessException(
                ErrorCode.SYSTEM_ERROR,
                f"删除文件失败: {file_path}, 错误: {str(e)}"
            )
    
    def file_exists(self, file_path: str) -> bool:
        """
        检查文件是否存在
        
        Args:
            file_path: 相对于应用目录的文件路径
            
        Returns:
            bool: 文件是否存在
            
        Example:
            if fm.file_exists("index.html"):
                content = fm.read_file("index.html")
        """
        try:
            full_path = self._validate_path(file_path)
            return full_path.exists() and full_path.is_file()
        except Exception:
            return False
    
    def list_files(
        self, 
        pattern: str = "*",
        recursive: bool = False
    ) -> List[str]:
        """
        列出应用目录中的所有文件
        
        Args:
            pattern: 文件名匹配模式，例如 "*.html"、"*.js"，默认 "*" 表示所有文件
            recursive: 是否递归搜索子目录，默认 False
            
        Returns:
            List[str]: 相对路径列表
            
        Example:
            html_files = fm.list_files("*.html")
            all_files = fm.list_files(recursive=True)
        """
        try:
            files = []
            
            if recursive:
                # 递归搜索
                for file_path in self.app_dir.rglob(pattern):
                    if file_path.is_file():
                        # 获取相对路径
                        rel_path = file_path.relative_to(self.app_dir)
                        files.append(str(rel_path))
            else:
                # 仅当前目录
                for file_path in self.app_dir.glob(pattern):
                    if file_path.is_file():
                        files.append(file_path.name)
            
            # 排序
            files.sort()
            logger.debug(f"列出文件: pattern={pattern}, 找到 {len(files)} 个文件")
            return files
            
        except Exception as e:
            logger.error(f"列出文件失败: {e}")
            raise BusinessException(
                ErrorCode.SYSTEM_ERROR,
                f"列出文件失败: {str(e)}"
            )
    
    def get_file_info(self, file_path: str) -> Dict[str, Union[str, int, bool]]:
        """
        获取文件信息
        
        Args:
            file_path: 相对于应用目录的文件路径
            
        Returns:
            Dict: 包含文件信息的字典，包括路径、大小、修改时间等
            
        Example:
            info = fm.get_file_info("index.html")
            # {'path': 'index.html', 'size': 1024, 'exists': True, ...}
        """
        try:
            full_path = self._validate_path(file_path)
            
            info = {
                "path": file_path,
                "full_path": str(full_path),
                "exists": full_path.exists(),
                "is_file": full_path.is_file() if full_path.exists() else False,
                "size": full_path.stat().st_size if full_path.exists() and full_path.is_file() else 0,
            }
            
            if full_path.exists() and full_path.is_file():
                import time
                stat = full_path.stat()
                info["modified_time"] = time.ctime(stat.st_mtime)
                info["created_time"] = time.ctime(stat.st_ctime)
            
            return info
            
        except Exception as e:
            logger.error(f"获取文件信息失败: {file_path}, 错误: {e}")
            raise BusinessException(
                ErrorCode.SYSTEM_ERROR,
                f"获取文件信息失败: {file_path}, 错误: {str(e)}"
            )
    
    def write_json(self, file_path: str, data: Union[Dict, List], indent: int = 2) -> bool:
        """
        写入 JSON 文件
        
        Args:
            file_path: 相对于应用目录的文件路径
            data: 要写入的数据（字典或列表）
            indent: JSON 缩进，默认 2
            
        Returns:
            bool: 是否写入成功
            
        Example:
            fm.write_json("config.json", {"key": "value"})
            fm.write_json("data.json", [1, 2, 3])
        """
        try:
            json_content = json.dumps(data, ensure_ascii=False, indent=indent)
            return self.write_file(file_path, json_content)
        except Exception as e:
            logger.error(f"写入 JSON 文件失败: {file_path}, 错误: {e}")
            raise BusinessException(
                ErrorCode.SYSTEM_ERROR,
                f"写入 JSON 文件失败: {file_path}, 错误: {str(e)}"
            )
    
    def read_json(
        self, 
        file_path: str, 
        default: Optional[Union[Dict, List]] = None
    ) -> Optional[Union[Dict, List]]:
        """
        读取 JSON 文件
        
        Args:
            file_path: 相对于应用目录的文件路径
            default: 如果文件不存在，返回的默认值，默认 None
            
        Returns:
            Union[Dict, List]: JSON 数据，如果文件不存在且提供了 default 则返回 default
            
        Example:
            config = fm.read_json("config.json")
            data = fm.read_json("data.json", default={})
        """
        try:
            content = self.read_file(file_path, default=None)
            if content is None:
                return default
            
            return json.loads(content)
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON 解析失败: {file_path}, 错误: {e}")
            raise BusinessException(
                ErrorCode.PARAMS_ERROR,
                f"JSON 文件格式错误: {file_path}, 错误: {str(e)}"
            )
        except BusinessException:
            if default is not None:
                return default
            raise
    
    def save_code_files(
        self,
        html_code: str,
        css_code: str = "",
        js_code: str = "",
        json_code: str = ""
    ) -> Dict[str, bool]:
        """
        保存标准的代码文件（index.html, style.css, script.js）
        
        Args:
            html_code: HTML 代码（必需）
            css_code: CSS 代码（可选）
            js_code: JavaScript 代码（可选）
            json_code: JSON 数据代码（可选）
            
        Returns:
            Dict[str, bool]: 每个文件的保存结果
            
        Example:
            results = fm.save_code_files(
                html_code="<html>...</html>",
                css_code="h1 { color: red; }",
                js_code="console.log('hello');"
            )
        """
        # 允许 html_code 为空（如果调用者单独处理文件保存）
        # 但如果没有 html_code，至少要有一个其他文件
        if not html_code and not css_code and not js_code and not json_code:
            raise BusinessException(
                ErrorCode.PARAMS_ERROR,
                "至少需要提供一个代码文件（HTML、CSS、JS 或 JSON）"
            )
        
        results = {}
        
        # 保存 HTML
        results["index.html"] = self.write_file("index.html", html_code)
        
        # 保存 CSS（如果提供）
        if css_code:
            results["style.css"] = self.write_file("style.css", css_code)
        
        # 保存 JavaScript（如果提供）
        if js_code:
            results["script.js"] = self.write_file("script.js", js_code)
        
        # 保存 JSON（如果提供）
        if json_code:
            results["papers.json"] = self.write_file("papers.json", json_code)
        
        logger.info(f"代码文件保存完成: {results}")
        return results
    
    def get_app_directory(self) -> str:
        """
        获取应用目录的绝对路径
        
        Returns:
            str: 应用目录路径
            
        Example:
            app_dir = fm.get_app_directory()
        """
        return str(self.app_dir)
    
    def clear_all_files(self, confirm: bool = False) -> bool:
        """
        清空应用目录下的所有文件（危险操作，需要确认）
        
        Args:
            confirm: 是否确认删除，默认 False
            
        Returns:
            bool: 是否清空成功
            
        Example:
            if confirm_delete:
                fm.clear_all_files(confirm=True)
        """
        if not confirm:
            raise BusinessException(
                ErrorCode.PARAMS_ERROR,
                "清空所有文件需要 confirm=True 确认"
            )
        
        try:
            # 删除所有文件
            deleted_count = 0
            for file_path in self.app_dir.rglob("*"):
                if file_path.is_file():
                    file_path.unlink()
                    deleted_count += 1
            
            logger.warning(f"已清空应用目录: {self.app_dir}, 删除 {deleted_count} 个文件")
            return True
            
        except Exception as e:
            logger.error(f"清空文件失败: {e}")
            raise BusinessException(
                ErrorCode.SYSTEM_ERROR,
                f"清空文件失败: {str(e)}"
            )

