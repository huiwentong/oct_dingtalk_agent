# simple_mcp_server_fast.py
import sys
import os
import json
from fastmcp import FastMCP

# 1. 挂载内部路径
sys.path.append(r'\\tools02.ds.com\pipeline\packages\int\oct\0.0.180\python')
sys.path.append(r'\\tools02.ds.com\pipeline\packages\ext\shotgun_api3\3.3.1\python')

from oct.data.shotgun.fast_sg import FastSg

mcp = FastMCP("hwt_simple_server")
def get_sg_client():
    return FastSg().client

# ----------------------------------------------------------------
# 工具 1: 检查场次信息
# ----------------------------------------------------------------
@mcp.tool(description="检查十月内部的shotgun/shotgrid中的实体(entity)场次的(Sequence)信息，仅支持根据名称和项目名进行等进行过滤")
def check_sequence(
    code: str=None,
    status:list=["sg_status_list", "is_not", "omt"],
    project_name:str='MK2'
) -> str:
    """
    获取场次信息
    查询范围约束标记:
    - [FIELD: code] ->  场次名称
    - [FILTER: status] -> 适配shotgun_api3函数find的filters中的单条过滤,如["sg_status_list", "is_not", "omt"]，主要适用于所查询的状态
    - [SCOPE: project_name] -> 默认仅限指定项目 (project_name)
    """
    try:
        filters = []
        filters.append(['project', 'name_is', project_name])
        filters.append(status)
        if code: filters.append(['code', 'is', code])


        sg = get_sg_client()
        seqs = sg.find(
            'Sequence', 
            filters, 
            ['code', 'sg_status_list', 'description', 'sg_cn_name', 'sg_summary_1', 'shots', 'sg_summary_2', 'sg_prioirty']
        )

        form_seqs = [
            {
                '场次名称': seq['code'], 
                '场次说明': seq['description'], 
                '场次中文名称': seq['sg_cn_name'], 
                '场次镜头数量': seq['sg_summary_1'], 
                '场次所包含的镜头': seq['shots'], 
                '场次优先级': seq['sg_prioirty'], 
                '场次总时长': seq['sg_summary_2'], 
                '场次状态': seq['sg_status_list'],

            } for seq in seqs]
        
        return json.dumps(form_seqs, indent=4, ensure_ascii=False)
    except Exception as e:
        return f'工具出现错误 {e}'

# ----------------------------------------------------------------
# 工具 2: 检查任务信息
# ----------------------------------------------------------------
@mcp.tool(description="检查十月内部的shotgun/shotgrid中的实体(entity)任务的(Task)信息, 仅支持根据名称、关联实体和项目名进行等进行过滤")
def check_task(
    code: str=None,
    entity: str=None,
    status:list=["sg_status_list", "is_not", "omt"],
    project_name:str='MK2'
) -> str:
    """
    获取指定的任务(Task)信息
    查询范围约束标记:
    - [FIELD: code] -> 版本名称
    - [FIELD: entity] -> 关联的镜头或资产名称 (如 's050010' 或 'char_hero')
    - [FILTER: status] -> 适配shotgun_api3函数find的filters中的单条过滤,如["sg_status_list", "is_not", "omt"]，主要适用于所查询的状态
    - [SCOPE: project_name] -> 默认仅限指定项目 (project_name)
    """
    try:

        filters = []
        filters.append(['project', 'name_is', project_name])
        filters.append(status)
        if code: filters.append(['code', 'is', code])
        if entity: filters.append(['entity', 'name_is', entity])

        sg = get_sg_client()
        tasks = sg.find(
            'Task', 
            filters, 
            ['content', 'sg_status_list', 'sg_last_version', 'task_assignees', 'created_at', 'entity', 'created_by']
        )
        form_tasks = [
            {
                '任务名称': task['content'],
                '任务状态': task['sg_status_list'],
                '最新版本': task['sg_last_version']['name'] if task['sg_last_version'] else None,
                '任务负责人': task['task_assignees'],
                '创建时间': str(task['created_at']), # 确保时间戳可序列化
                '所属实体': task['entity']['name'] if task['entity'] else None,
                '创建人': task['created_by']['name'] if task['created_by'] else None,
                '环节名称': task['step']['name'] if task['step'] else None
            } for task in tasks
        ]
        
        return json.dumps(form_tasks, indent=4, ensure_ascii=False)
    except Exception as e:
        return f'工具出现错误 {e},输入参数{code} {entity} {status} {project_name}'

# ----------------------------------------------------------------
# 工具 3: 检查资产信息 (占位，根据你的原始代码逻辑补充)
# ----------------------------------------------------------------
@mcp.tool(description="检查十月内部的shotgun/shotgrid中的实体(entity)资产的(Asset)信息,仅支持根据名称、资产类别和项目名进行等进行过滤")
def check_asset(
    code: str = None, 
    sg_asset_type: str = None, 
    status: list = ["sg_status_list", "is_not", "omt"],
    project_name: str = "MK2"
) -> str:
    """
    获取指定的资产（Asset）信息
    查询范围约束标记:
    - [FIELD: code] -> 资产名称
    - [FIELD: sg_asset_type] -> 资产类别 (可选: 'CH','ENV','PROP','FLG','EFX','ASB','CRD','SCN')
    - [FILTER: status] -> 适配shotgun_api3函数find的filters中的单条过滤,如["sg_status_list", "is_not", "omt"]，主要适用于所查询的状态
    - [SCOPE: project_name] -> 默认仅限指定项目 (project_name)
    """
    try:
        filters = []
        filters.append(['project', 'name_is', project_name])
        filters.append(status)
        if sg_asset_type: filters.append(['sg_asset_type', 'name_is', sg_asset_type])
        if code: filters.append(['code', 'is', code])

        sg = get_sg_client()
        assets = sg.find(
            'Asset', 
            filters, 
            ['code', 'sg_asset_type', 'sg_classify_code', 'sg_cname', 'sg_anim_asset_priority', 'description', 'sg_level', 'sequences', 'shots', 'sg_status_list']
        )

        form_assets = [
            {
                '资产名称': asset['code'],
                '资产状态': asset['sg_status_list'],
                '资产中文名': asset['sg_cname'],
                '资产分类': asset['sg_classify_code'],
                '资产动画优先级': asset['sg_anim_asset_priority'],
                '资产描述': asset['description'],
                '资产级别': asset['sg_level'],
                '资产参与的场次': asset['sequences'],
                '资产参与的镜头': asset['shots'],
                '资产类别': asset['sg_asset_type']['name'] if asset['sg_asset_type'] else None,
            } for asset in assets
        ]
        
        return json.dumps(form_assets, indent=4, ensure_ascii=False)
    except Exception as e:
        return f'工具出现错误 {e}'


# ----------------------------------------------------------------
# 工具 4: 检查镜头信息
# ----------------------------------------------------------------
@mcp.tool(description="检查十月内部的shotgun/shotgrid中的实体(entity)镜头的(Shot)信息, 仅支持根据名称、场次名称和项目名进行等进行过滤")
def check_shot(
    code: str = None, 
    seq_name: str = None, 
    status: list = ["sg_status_list", "is_not", "omt"],
    project_name: str = "MK2"
) -> str:
    """
    获取指定的镜头(Shot)信息
    查询范围约束标记:
    - [FIELD: code] -> 镜头名称
    - [FIELD: seq_name] -> 镜头所属场次名称
    - [FILTER: status] -> 适配shotgun_api3函数find的filters中的单条过滤,如["sg_status_list", "is_not", "omt"]，主要适用于所查询的状态
    - [SCOPE: project_name] -> 默认仅限指定项目 (project_name)
    """

    try:
        filters = []
        filters.append(['project', 'name_is', project_name])
        filters.append(status)
        if seq_name: filters.append(['sg_sequence', 'name_is', seq_name])
        if code: filters.append(['code', 'is', code])

        sg = get_sg_client()
        shots = sg.find(
            'Shot', 
            filters, 
            ['code', 'sg_sequence', 'sg_status_list', 'assets', 'sg_cut_out', 'sg_cut_in', 'sg_cut_duration', 'sg_list_1']
        )
        form_shots = [
            {
                '镜头名称': shot['code'],
                '镜头状态': shot['sg_status_list'],
                '镜头起始帧': shot['sg_cut_in'],
                '镜头结束帧': shot['sg_cut_out'],
                '剪辑备注': shot['sg_list_1'],
                '镜头持续帧数': shot['sg_cut_duration'],
                '镜头包含的资产': shot['assets'],
                '场次名称': shot['sg_sequence'] if shot['sg_sequence'] else None,
            } for shot in shots
        ]
        
        return json.dumps(form_shots, indent=4, ensure_ascii=False)
    except Exception as e:
        return f'工具出现错误 {e}'

# ----------------------------------------------------------------
# 工具 5: 检查版本信息
# ----------------------------------------------------------------
@mcp.tool(description="检查十月内部的shotgun/shotgrid中的实体(entity)版本的(Version)信息, 仅支持根据名称、关联实体、发布类型、关联任务和项目名进行等进行过滤")
def check_version(
    code: str = None, 
    entity_name: str = None, 
    publish_type: str = None, 
    task_name: str = None, 
    status: list = ["sg_status_list", "is_not", "omt"],
    project_name: str = "MK2"
    ) -> str:
    """
    获取指定的版本(Version)信息
    查询范围约束标记:
    - [FIELD: code] -> 版本名称
    - [FIELD: entity_name] -> 关联的镜头或资产名称 (如 's050010' 或 'char_hero')
    - [FIELD: publish_type] -> 发布类型 (可选: 'Publish' 或 'Daily' 或 'Submit')
    - [FIELD: task_name] -> 关联的任务 (如 'animation' 'model')
    - [FILTER: status] -> 适配shotgun_api3函数find的filters中的单条过滤,如["sg_status_list", "is_not", "omt"]，主要适用于所查询的状态
    - [SCOPE: project_name] -> 默认仅限指定项目 (project_name)
    """
    try:
        sg = get_sg_client()

        filters = []
        filters.append(['project', 'name_is', project_name])
        filters.append(status)
        if publish_type: filters.append(['sg_version_type', 'is', publish_type])
        if code: filters.append(['code', 'is', code])
        if entity_name: filters.append(['entity', 'name_is', entity_name])
        if task_name: filters.append(['sg_task', 'name_is', task_name])


        vers = sg.find(
            'Version', 
            filters, 
            ['code', 'sg_status_list', 'sg_version_type', 'sg_path_to_geometry', 'sg_path_to_movie', 'sg_task', 'user', 'description', 'created_at']
        )
        form_vers = [
            {
                '版本名称': ver['code'],
                '版本状态': ver['sg_status_list'],
                '版本发布类型': ver['sg_version_type'],
                '版本工程文件位置': ver['sg_path_to_geometry'],
                '版本拍屏文件位置': ver['sg_path_to_movie'],
                '版本关联的任务': ver['sg_task']['name'] if ver['sg_task'] else None,
                '版本发布人': ver['user'],
                '版本描述': ver['description'],
                '版本发布日期': str(ver['created_at']),
            } for ver in vers
        ]
        
        return json.dumps(form_vers, indent=4, ensure_ascii=False)
    except Exception as e:
        return f'工具出现错误 {e},输入参数{code} {entity_name} {publish_type} {project_name} {task_name} {status}'


if __name__ == "__main__":
    # FastMCP 默认会自动处理 asyncio 运行循环和 stdio 传输
    mcp.run(transport="stdio")