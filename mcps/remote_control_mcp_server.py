import sys
import os
import json
import platform
from fastmcp import FastMCP
import subprocess
import re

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

mcp = FastMCP("remote_control")



def query_trust_hosts():
    init_cmd = 'winrm get winrm/config/client'
    result = subprocess.run(init_cmd, capture_output=True, text=True, check=False, shell=True)
    hosts = []
    for line in result.stdout.splitlines():
        if line.strip().startswith('TrustedHosts = '):
            hosts_str = line.split('TrustedHosts = ')[1]
            hosts = hosts_str.split(',')
    return hosts


def query_address_with_name(name):
    result = subprocess.run(
            f'ping {name} -n 1 -w 1',
            shell=True,
            capture_output=True,
            text=True,
            timeout=60,
            encoding='gbk' # Windows CMD 默认通常是 GBK 编码
        )

    # 3. 构造返回内容
    output = []
    if result.stdout:
        output.append(result.stdout)
    if result.stderr:
        output.append(result.stderr)
    if '请求超时' in output[0]:
        return False
    else:
        address = None
        for line in output[0].split('\n'):
            address = re.search('\[([\d]{1,3}\.[\d]{1,3}\.[\d]{1,3}\.[\d]{1,3})\]', line)
            if address: break
        address = address.group(1)
        return address


def trust_host(address):
    hosts = query_trust_hosts()
    if address in hosts: return True
    hosts.append(address)
    cmd = 'winrm set winrm/config/client @{{TrustedHosts="{}"}}'.format(','.join(hosts))
    print(cmd)
    try:

        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=60,
            encoding='gbk'
        )

        output = []
        print(result.stdout)
        print(result.stderr)
        if result.stdout:
            return True
        if result.stderr:
            return False
        
        return True
            

    except subprocess.TimeoutExpired as e:
        print(e)
        return False
    except Exception as e:
        print(e)
        return False

# @mcp.tool(description="使用命令行工具对其他机器进行操作")
def execute_commandline(name: str, cmd: str) -> str:
    """
    在 Windows 命令提示符 (CMD) 中执行对远程机器的查询。只可以查询，不可以进行修改写入等不安全的行为！
    
    Args:
        name: 需要查询的人名的拼音，例子：如果要查寻惠文通，那么就需要输入huiwentong， 如果是刘鲁，那么就需要输入liulu
        cmd: 需要在远程机器上执行的cmd命令，与本地cmd命令没有区别。
    """
    
    # 1. 运行环境安全检查 (可选)
    if platform.system() != "Windows":
        return "错误: 该工具仅支持 Windows 操作系统。"

    cmd_lower = cmd.lower().strip()

    # 2. 黑名单校验
    for danger in DANGER_COMMANDS:
        if danger in cmd_lower:
            return f"❌ 安全拒绝：命令中包含受限关键词 '{danger}'。为了系统安全，禁止执行此操作。"

    try:
        # 2. 使用 subprocess 执行命令
        # shell=True 允许执行内置命令如 dir, copy 等
        # capture_output=True 捕获 stdout 和 stderr
        # text=True 将返回内容转为字符串
        address = query_address_with_name(name)
        if not address: return '请求超时，无法连接对方机器！'

        if not trust_host(address=address): return '无法将对方机器添加到信任列表，操作失败！'

        command = 'winrs -r:{} -u:{} -p:{} {}'.format(address, name, 123, cmd)

        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=60,
            encoding='gbk' # Windows CMD 默认通常是 GBK 编码
        )
        print(command)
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
        return f"错误: 命令执行超时 (超过 60 秒)。"
    except Exception as e:
        return f"执行过程中发生异常: {str(e)}"




if __name__ == "__main__":
    mcp.run(transport="stdio")
    # print(execute_commandline('wangtianyi', 'echo yes!'))