"""
路径工具
为整个工程提供统一的绝对路径
"""
import os


def get_project_root() -> str:
    """
    获取工程所在的目录
    :return: 字符串根目录
    """
    # 获取当前文件路径
    current_file = os.path.abspath(__file__)
    # 获取当前文件所在目录
    current_dir = os.path.dirname(current_file)
    # 获取工程根目录
    project_root = os.path.dirname(current_dir)
    return project_root


def get_abs_path(relative_path: str) -> str:
    """
    获取绝对路径，支持绝对路径、~ 和环境变量。
    :param relative_path: 相对路径或可展开路径
    :return: 绝对路径
    """
    expanded_path = os.path.expandvars(os.path.expanduser(relative_path))
    if os.path.isabs(expanded_path):
        return os.path.abspath(expanded_path)

    project_root = get_project_root()
    abs_path = os.path.join(project_root, expanded_path)
    return abs_path


if __name__ == '__main__':
    print(get_project_root())
    print(get_abs_path('config/config.yml'))
