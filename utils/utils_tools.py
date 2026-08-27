import yaml
from pathlib import Path
import os

def get_yml_config():
    config_path = Path(__file__).resolve().parent.parent / "config.yml"
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    return config

def get_socket_port() -> int:
    
    return get_yml_config().get("socket_port", 12345)

def get_mcps_dict() -> dict:
    config = get_yml_config()
    mcp_dict = {}
    self_dir = Path(__file__).resolve().parent.parent.as_posix()
    for item in os.listdir(self_dir + config.get("mcps", "")):
        item_path = os.path.join(self_dir + config.get("mcps", ""), item).replace("\\", "/")
        name = item.split('.')[0]
        if '_bak' in name:
            continue
        mcp_dict[name] = item_path
    return mcp_dict

def get_max_socket_byte() -> int:
    config = get_yml_config()
    return config.get("max_socket_byte", 4096)

def get_llm_info() -> dict:
    config = get_yml_config()
    return config.get("api_keys", {})

def get_robot_info() -> dict:
    config = get_yml_config()
    return config.get("ding_robot_info", {})

def get_sys_prompt() -> str:
    config = get_yml_config()
    return config.get("system_prompt", '')

def get_conversation_rounds() -> int:
    config = get_yml_config()
    return config.get("conversation_rounds", 20)

def get_model_max_token() -> int:
    config = get_yml_config()
    return config.get("model_max_token", 6000)