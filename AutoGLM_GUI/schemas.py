"""Shared Pydantic models for the AutoGLM-GUI API."""

from pydantic import BaseModel, Field


class APIModelConfig(BaseModel):
    base_url: str | None = None
    api_key: str | None = None
    model_name: str | None = None
    max_tokens: int = 3000
    temperature: float = 0.0
    top_p: float = 0.85
    frequency_penalty: float = 0.2


class APIAgentConfig(BaseModel):
    max_steps: int = 100
    device_id: str | None = None
    lang: str = "cn"
    system_prompt: str | None = None
    verbose: bool = True


class InitRequest(BaseModel):
    model: APIModelConfig | None = Field(default=None, alias="model_config")
    agent: APIAgentConfig | None = Field(default=None, alias="agent_config")


class ChatRequest(BaseModel):
    message: str
    device_id: str  # 设备 ID（必填）


class ChatResponse(BaseModel):
    result: str
    steps: int
    success: bool


class StatusResponse(BaseModel):
    version: str
    initialized: bool
    step_count: int


class ResetRequest(BaseModel):
    device_id: str  # 设备 ID（必填）


class ScreenshotRequest(BaseModel):
    device_id: str | None = None


class ScreenshotResponse(BaseModel):
    success: bool
    image: str  # base64 encoded PNG
    width: int
    height: int
    is_sensitive: bool
    error: str | None = None


class TapRequest(BaseModel):
    x: int
    y: int
    device_id: str | None = None
    delay: float = 0.0


class TapResponse(BaseModel):
    success: bool
    error: str | None = None


class SwipeRequest(BaseModel):
    start_x: int
    start_y: int
    end_x: int
    end_y: int
    duration_ms: int | None = None
    device_id: str | None = None
    delay: float = 0.0


class SwipeResponse(BaseModel):
    success: bool
    error: str | None = None


class TouchDownRequest(BaseModel):
    x: int
    y: int
    device_id: str | None = None
    delay: float = 0.0


class TouchDownResponse(BaseModel):
    success: bool
    error: str | None = None


class TouchMoveRequest(BaseModel):
    x: int
    y: int
    device_id: str | None = None
    delay: float = 0.0


class TouchMoveResponse(BaseModel):
    success: bool
    error: str | None = None


class TouchUpRequest(BaseModel):
    x: int
    y: int
    device_id: str | None = None
    delay: float = 0.0


class TouchUpResponse(BaseModel):
    success: bool
    error: str | None = None


class DeviceListResponse(BaseModel):
    devices: list[dict]


class ConfigResponse(BaseModel):
    """配置读取响应."""

    base_url: str
    model_name: str
    api_key: str  # 返回实际值（明文）
    source: str  # "CLI arguments" | "environment variables" | "config file (...)" | "default"
    conflicts: list[dict] | None = None  # 配置冲突信息（可选）
    # conflicts 示例：
    # [
    #   {
    #     "field": "base_url",
    #     "file_value": "http://localhost:8080/v1",
    #     "override_value": "https://api.example.com",
    #     "override_source": "CLI arguments"
    #   }
    # ]


class ConfigSaveRequest(BaseModel):
    """配置保存请求."""

    base_url: str
    model_name: str = "autoglm-phone-9b"
    api_key: str | None = None


class WiFiConnectRequest(BaseModel):
    device_id: str | None = None
    port: int = 5555


class WiFiConnectResponse(BaseModel):
    success: bool
    message: str
    device_id: str | None = None
    address: str | None = None
    error: str | None = None


class WiFiDisconnectRequest(BaseModel):
    device_id: str


class WiFiDisconnectResponse(BaseModel):
    success: bool
    message: str
    error: str | None = None


# ============================================================
# Boss 直聘自动投递相关模型
# ============================================================

from datetime import datetime
from pydantic import field_validator


class ApplyConfig(BaseModel):
    """投递配置"""

    # 筛选条件
    city: str  # 城市
    job_title: str  # 岗位关键词
    salary_min: int | None = None  # 最低薪资 (K)
    salary_max: int | None = None  # 最高薪资 (K)
    company_sizes: list[str] = []  # 公司规模 ["0-20人", "20-99人", ...]
    experience: str | None = None  # 经验要求

    # AI 匹配
    resume_summary: str = ""  # 简历摘要
    match_threshold: int = 60  # 匹配度阈值 (0-100)

    # 限制
    daily_limit: int = 50  # 每日上限

    @field_validator("salary_min", "salary_max", mode="before")
    @classmethod
    def validate_salary(cls, v: int | None) -> int | None:
        if v is not None and v < 0:
            raise ValueError("薪资不能为负数")
        return v

    @field_validator("match_threshold")
    @classmethod
    def validate_threshold(cls, v: int) -> int:
        if not 0 <= v <= 100:
            raise ValueError("匹配阈值必须在 0-100 之间")
        return v

    @field_validator("daily_limit")
    @classmethod
    def validate_daily_limit(cls, v: int) -> int:
        if v < 1:
            raise ValueError("每日上限至少为 1")
        return v

    def model_post_init(self, __context) -> None:
        """验证薪资范围"""
        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_min > self.salary_max
        ):
            raise ValueError("最低薪资不能大于最高薪资")


class ApplyRecord(BaseModel):
    """单条投递记录"""

    job_id: str  # 职位唯一标识
    company: str  # 公司名
    title: str  # 职位名
    salary: str  # 薪资
    match_score: int  # 匹配分数
    applied_at: datetime  # 投递时间
    status: str  # "applied" | "skipped"
    skip_reason: str | None = None  # 跳过原因


class MatchResult(BaseModel):
    """JD 匹配分析结果"""

    score: int  # 匹配分数 (0-100)
    reason: str  # 匹配/不匹配原因
    highlights: list[str] = []  # 匹配亮点
    concerns: list[str] = []  # 不匹配点


class JobInfo(BaseModel):
    """职位信息"""

    job_id: str
    company: str
    title: str
    salary: str
    jd_text: str  # 职位描述


class ApplyResult(BaseModel):
    """投递会话结果"""

    scanned_count: int = 0  # 已扫描数量
    applied_count: int = 0  # 已投递数量
    skipped_count: int = 0  # 已跳过数量
    error_count: int = 0  # 错误数量
    stopped_reason: str | None = None  # 停止原因


class ApplyProgress(BaseModel):
    """投递进度（用于 WebSocket 推送）"""

    scanned_count: int
    applied_count: int
    skipped_count: int
    current_job: JobInfo | None = None
    status: str  # "running" | "stopped" | "completed"


# API 请求/响应模型
class BossConfigSaveRequest(BaseModel):
    """Boss 配置保存请求"""

    config: ApplyConfig


class BossConfigResponse(BaseModel):
    """Boss 配置响应"""

    config: ApplyConfig | None
    exists: bool


class BossStartRequest(BaseModel):
    """启动投递请求"""

    device_id: str


class BossStartResponse(BaseModel):
    """启动投递响应"""

    success: bool
    message: str


class BossStopResponse(BaseModel):
    """停止投递响应"""

    success: bool
    result: ApplyResult | None


class BossRecordsRequest(BaseModel):
    """查询记录请求"""

    date: str | None = None  # 日期过滤 YYYY-MM-DD
    page: int = 1
    page_size: int = 20


class BossRecordsResponse(BaseModel):
    """查询记录响应"""

    records: list[ApplyRecord]
    total: int
    page: int
    page_size: int


class BossStatsResponse(BaseModel):
    """统计信息响应"""

    today_applied: int
    today_skipped: int
    total_applied: int
    total_skipped: int
    daily_limit: int
