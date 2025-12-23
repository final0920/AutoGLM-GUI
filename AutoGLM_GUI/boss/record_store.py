"""Boss 投递记录存储模块"""

from datetime import date, datetime
from pathlib import Path

from pydantic import BaseModel

from AutoGLM_GUI.logger import logger
from AutoGLM_GUI.schemas import ApplyRecord

# 默认记录文件
DEFAULT_CONFIG_DIR = Path.home() / ".config" / "autoglm"
DEFAULT_RECORDS_FILE = DEFAULT_CONFIG_DIR / "boss_records.json"


class RecordsData(BaseModel):
    """记录数据结构"""

    records: list[ApplyRecord] = []


class ApplyRecordStore:
    """投递记录存储管理器"""

    def __init__(self, records_path: Path | None = None):
        self.records_path = records_path or DEFAULT_RECORDS_FILE
        self._data: RecordsData | None = None

    def _ensure_loaded(self) -> RecordsData:
        """确保数据已加载"""
        if self._data is None:
            self._data = self._load_from_file()
        return self._data

    def _load_from_file(self) -> RecordsData:
        """从文件加载记录"""
        if not self.records_path.exists():
            return RecordsData()

        try:
            content = self.records_path.read_text(encoding="utf-8")
            return RecordsData.model_validate_json(content)
        except Exception as e:
            logger.error(f"加载记录失败: {e}")
            return RecordsData()

    def _save_to_file(self) -> None:
        """保存记录到文件"""
        if self._data is None:
            return

        self.records_path.parent.mkdir(parents=True, exist_ok=True)
        self.records_path.write_text(
            self._data.model_dump_json(indent=2), encoding="utf-8"
        )

    def add_record(self, record: ApplyRecord) -> None:
        """添加投递记录"""
        data = self._ensure_loaded()
        data.records.append(record)
        self._save_to_file()
        logger.debug(f"已添加记录: {record.company} - {record.title}")

    def get_records(
        self,
        filter_date: date | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[ApplyRecord], int]:
        """
        获取记录列表

        Args:
            filter_date: 按日期过滤
            page: 页码（从 1 开始）
            page_size: 每页数量

        Returns:
            (记录列表, 总数)
        """
        data = self._ensure_loaded()
        records = data.records

        # 日期过滤
        if filter_date is not None:
            records = [r for r in records if r.applied_at.date() == filter_date]

        # 按时间倒序
        records = sorted(records, key=lambda r: r.applied_at, reverse=True)

        total = len(records)

        # 分页
        start = (page - 1) * page_size
        end = start + page_size
        records = records[start:end]

        return records, total

    def get_record_by_job_id(self, job_id: str) -> ApplyRecord | None:
        """根据 job_id 查询记录"""
        data = self._ensure_loaded()
        for record in data.records:
            if record.job_id == job_id:
                return record
        return None

    def is_duplicate(self, job_id: str, company: str, title: str) -> bool:
        """
        检查是否重复投递

        Args:
            job_id: 职位 ID
            company: 公司名
            title: 职位名

        Returns:
            True 如果已存在相同 job_id 或 (company, title) 组合
        """
        data = self._ensure_loaded()
        for record in data.records:
            # 检查 job_id
            if record.job_id == job_id:
                return True
            # 检查 company + title 组合
            if record.company == company and record.title == title:
                return True
        return False

    def get_today_count(self, status: str | None = None) -> int:
        """
        获取今日投递/跳过数量

        Args:
            status: 过滤状态 ("applied" | "skipped")，None 表示全部

        Returns:
            今日记录数量
        """
        data = self._ensure_loaded()
        today = date.today()
        count = 0
        for record in data.records:
            if record.applied_at.date() == today:
                if status is None or record.status == status:
                    count += 1
        return count

    def get_total_count(self, status: str | None = None) -> int:
        """
        获取总投递/跳过数量

        Args:
            status: 过滤状态 ("applied" | "skipped")，None 表示全部

        Returns:
            总记录数量
        """
        data = self._ensure_loaded()
        if status is None:
            return len(data.records)
        return sum(1 for r in data.records if r.status == status)

    def clear(self) -> None:
        """清空所有记录（用于测试）"""
        self._data = RecordsData()
        self._save_to_file()

    def reload(self) -> None:
        """重新从文件加载（用于测试）"""
        self._data = None
