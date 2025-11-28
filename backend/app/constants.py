"""
常量定义
"""


class AppConstant:
    """应用常量"""
    # 注意：实际使用的路径从 settings.code_output_root_dir 获取
    # 这里保留作为默认值，但不再使用
    CODE_OUTPUT_ROOT_DIR = "./tmp/code_output"


class CodeGenTypeEnum:
    """代码生成类型枚举"""
    MULTI_FILE = "multi_file"

