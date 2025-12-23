"""Boss 直聘自动投递 API 路由"""

from datetime import date

from fastapi import APIRouter, HTTPException

from AutoGLM_GUI.boss import ApplyRecordStore, BossAgent, BossConfigStore
from AutoGLM_GUI.logger import logger
from AutoGLM_GUI.schemas import (
    ApplyConfig,
    BossConfigResponse,
    BossConfigSaveRequest,
    BossRecordsRequest,
    BossRecordsResponse,
    BossStartRequest,
    BossStartResponse,
    BossStatsResponse,
    BossStopResponse,
)
from AutoGLM_GUI.state import agents

router = APIRouter(prefix="/api/boss", tags=["boss"])

# 全局存储实例
_config_store = BossConfigStore()
_record_store = ApplyRecordStore()

# 运行中的 BossAgent 实例
_boss_agents: dict[str, BossAgent] = {}


@router.get("/config", response_model=BossConfigResponse)
async def get_config() -> BossConfigResponse:
    """获取 Boss 配置"""
    config = _config_store.load_config()
    return BossConfigResponse(config=config, exists=config is not None)


@router.post("/config", response_model=BossConfigResponse)
async def save_config(request: BossConfigSaveRequest) -> BossConfigResponse:
    """保存 Boss 配置"""
    config = request.config

    # 验证简历摘要非空
    if not config.resume_summary or not config.resume_summary.strip():
        raise HTTPException(status_code=400, detail="简历摘要不能为空")

    _config_store.save_config(config)
    logger.info(f"Boss 配置已保存: {config.city} - {config.job_title}")
    return BossConfigResponse(config=config, exists=True)


@router.delete("/config")
async def delete_config() -> dict:
    """删除 Boss 配置"""
    deleted = _config_store.delete_config()
    return {"success": deleted}


@router.post("/start", response_model=BossStartResponse)
async def start_auto_apply(request: BossStartRequest) -> BossStartResponse:
    """启动自动投递"""
    device_id = request.device_id

    # 检查设备是否已初始化
    if device_id not in agents:
        raise HTTPException(status_code=400, detail="设备未初始化，请先初始化设备")

    # 检查是否已在运行
    if device_id in _boss_agents and _boss_agents[device_id].is_running:
        raise HTTPException(status_code=400, detail="该设备已有投递任务在运行")

    # 加载配置
    config = _config_store.load_config()
    if config is None:
        raise HTTPException(status_code=400, detail="请先配置投递条件")

    # 验证简历摘要
    if not config.resume_summary or not config.resume_summary.strip():
        raise HTTPException(status_code=400, detail="请先填写简历摘要")

    # 创建 BossAgent
    phone_agent = agents[device_id]
    boss_agent = BossAgent(
        phone_agent=phone_agent,
        config=config,
        record_store=_record_store,
    )
    _boss_agents[device_id] = boss_agent

    # TODO: 异步启动投递任务
    logger.info(f"启动自动投递: device={device_id}, city={config.city}, job={config.job_title}")

    return BossStartResponse(success=True, message="投递任务已启动")


@router.post("/stop", response_model=BossStopResponse)
async def stop_auto_apply(request: BossStartRequest) -> BossStopResponse:
    """停止自动投递"""
    device_id = request.device_id

    if device_id not in _boss_agents:
        raise HTTPException(status_code=400, detail="没有运行中的投递任务")

    boss_agent = _boss_agents[device_id]
    boss_agent.stop()

    return BossStopResponse(success=True, result=boss_agent.result)


@router.get("/records", response_model=BossRecordsResponse)
async def get_records(
    filter_date: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> BossRecordsResponse:
    """查询投递记录"""
    parsed_date = None
    if filter_date:
        try:
            parsed_date = date.fromisoformat(filter_date)
        except ValueError:
            raise HTTPException(status_code=400, detail="日期格式错误，应为 YYYY-MM-DD")

    records, total = _record_store.get_records(
        filter_date=parsed_date,
        page=page,
        page_size=page_size,
    )

    return BossRecordsResponse(
        records=records,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/stats", response_model=BossStatsResponse)
async def get_stats() -> BossStatsResponse:
    """获取统计信息"""
    config = _config_store.load_config()
    daily_limit = config.daily_limit if config else 50

    return BossStatsResponse(
        today_applied=_record_store.get_today_count(status="applied"),
        today_skipped=_record_store.get_today_count(status="skipped"),
        total_applied=_record_store.get_total_count(status="applied"),
        total_skipped=_record_store.get_total_count(status="skipped"),
        daily_limit=daily_limit,
    )
