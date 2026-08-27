from fastmcp import FastMCP
import subprocess
import platform
import os

mcp = FastMCP("WindowsCommandLineExecutor")

DANGER_COMMANDS = [
    "del", "erase",      # 删除文件
    "rd", "rmdir",       # 删除目录
    "format",            # 格式化磁盘
    "mkfs",              # 创建文件系统
    "shutdown", "reboot",# 关机重启
    "net user",          # 修改用户账户
    "reg delete",        # 删除注册表
    "taskkill /f",       # 强制结束进程
]


@mcp.tool()
def execute_commandline(command: str, timeout: int = 30) -> str:
    """
    在 Windows 命令提示符 (CMD) 中执行指定的命令并返回输出结果。
    
    Args:
        command: 要执行的完整命令行字符串 (例如: 'dir', 'ipconfig /all', 'ping www.google.com')
        timeout: 命令执行的最长等待时间（秒），默认为 30 秒。
    """
    
    # 1. 运行环境安全检查 (可选)
    if platform.system() != "Windows":
        return "错误: 该工具仅支持 Windows 操作系统。"

    cmd_lower = command.lower().strip()

    # 2. 黑名单校验
    for danger in DANGER_COMMANDS:
        if danger in cmd_lower:
            return f"❌ 安全拒绝：命令中包含受限关键词 '{danger}'。为了系统安全，禁止执行此操作。"

    try:
        # 2. 使用 subprocess 执行命令
        # shell=True 允许执行内置命令如 dir, copy 等
        # capture_output=True 捕获 stdout 和 stderr
        # text=True 将返回内容转为字符串
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding='gbk' # Windows CMD 默认通常是 GBK 编码
        )

        # 3. 构造返回内容
        output = []
        if result.stdout:
            output.append(f"--- 标准输出 ---\n{result.stdout}")
        if result.stderr:
            output.append(f"--- 错误输出 ---\n{result.stderr}")
        
        # 如果没有任何输出
        if not output:
            return f"命令执行完成，退出代码: {result.returncode} (无输出内容)"
            
        return "\n".join(output)

    except subprocess.TimeoutExpired:
        return f"错误: 命令执行超时 (超过 {timeout} 秒)。"
    except Exception as e:
        return f"执行过程中发生异常: {str(e)}"

# @mcp.tool()
# def get_current_directory() -> str:
#     """获取当前工作目录的绝对路径"""
#     return os.getcwd()

if __name__ == "__main__":
    mcp.run(transport="stdio")