"""
Agent Prompts 模块
存储各个 Agent 的系统提示词
"""
import os
from pathlib import Path


def get_prompt_file_path(prompt_name: str) -> Path:
    """
    获取提示词文件路径
    
    Args:
        prompt_name: 提示词文件名（不包含扩展名），例如 "project_planner_prompt"
        
    Returns:
        Path: 提示词文件的路径
    """
    current_dir = Path(__file__).parent
    return current_dir / f"{prompt_name}.txt"


def load_prompt(prompt_name: str) -> str:
    """
    加载提示词文件内容
    
    Args:
        prompt_name: 提示词文件名（不包含扩展名），例如 "project_planner_prompt"
        
    Returns:
        str: 提示词内容
        
    Raises:
        FileNotFoundError: 如果文件不存在
    """
    prompt_path = get_prompt_file_path(prompt_name)
    
    if not prompt_path.exists():
        raise FileNotFoundError(f"提示词文件不存在: {prompt_path}")
    
    with open(prompt_path, 'r', encoding='utf-8') as f:
        return f.read().strip()
