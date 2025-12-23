"""Boss 投递记录相关的属性测试

**Feature: boss-auto-apply**
"""

import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

from hypothesis import given, settings, strategies as st

from AutoGLM_GUI.boss.record_store import ApplyRecordStore
from AutoGLM_GUI.schemas import ApplyRecord


# ============================================================
# 策略定义
# ============================================================

valid_job_ids = st.text(
    alphabet="abcdefghijklmnopqrstuvwxyz0123456789", min_size=5, max_size=20
)
valid_companies = st.sampled_from(["阿里巴巴", "腾讯", "字节跳动", "美团", "京东", "百度"])
valid_titles = st.sampled_from(
    ["Python 后端", "Java 开发", "前端工程师", "数据分析师", "产品经理"]
)
valid_salaries = st.sampled_from(["15-25K", "20-35K", "25-40K", "30-50K"])
valid_scores = st.integers(min_value=0, max_value=100)
valid_statuses = st.sampled_from(["applied", "skipped"])
valid_skip_reasons = st.one_of(
    st.just(None),
    st.sampled_from(["匹配度低", "重复投递", "不符合筛选条件"]),
)


@st.composite
def valid_apply_record(draw, applied_at: datetime | None = None):
    """生成有效的 ApplyRecord"""
    status = draw(valid_statuses)
    return ApplyRecord(
        job_id=draw(valid_job_ids),
        company=draw(valid_companies),
        title=draw(valid_titles),
        salary=draw(valid_salaries),
        match_score=draw(valid_scores),
        applied_at=applied_at or datetime.now(),
        status=status,
        skip_reason=draw(valid_skip_reasons) if status == "skipped" else None,
    )


@st.composite
def valid_apply_record_with_date(draw, target_date: date):
    """生成指定日期的 ApplyRecord"""
    status = draw(valid_statuses)
    # 在指定日期的随机时间
    hour = draw(st.integers(min_value=0, max_value=23))
    minute = draw(st.integers(min_value=0, max_value=59))
    applied_at = datetime.combine(target_date, datetime.min.time().replace(hour=hour, minute=minute))
    
    return ApplyRecord(
        job_id=draw(valid_job_ids),
        company=draw(valid_companies),
        title=draw(valid_titles),
        salary=draw(valid_salaries),
        match_score=draw(valid_scores),
        applied_at=applied_at,
        status=status,
        skip_reason=draw(valid_skip_reasons) if status == "skipped" else None,
    )


# ============================================================
# Property 4: 去重检查正确性
# **Validates: Requirements 3.1, 3.2**
# ============================================================


@given(record=valid_apply_record())
@settings(max_examples=100)
def test_duplicate_by_job_id(record: ApplyRecord):
    """
    **Feature: boss-auto-apply, Property 4: 去重检查正确性**
    **Validates: Requirements 3.1, 3.2**

    For any job with job_id that exists in ApplyRecord,
    is_duplicate should return true.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        store = ApplyRecordStore(Path(tmpdir) / "records.json")

        # 添加记录
        store.add_record(record)

        # 使用相同 job_id 检查应该返回 True
        assert store.is_duplicate(record.job_id, "其他公司", "其他职位") is True


@given(record=valid_apply_record())
@settings(max_examples=100)
def test_duplicate_by_company_title(record: ApplyRecord):
    """
    **Feature: boss-auto-apply, Property 4: 去重检查正确性**
    **Validates: Requirements 3.1, 3.2**

    For any job with (company, title) combination that exists in ApplyRecord,
    is_duplicate should return true.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        store = ApplyRecordStore(Path(tmpdir) / "records.json")

        # 添加记录
        store.add_record(record)

        # 使用相同 company + title 检查应该返回 True
        assert store.is_duplicate("different_id", record.company, record.title) is True


@given(record=valid_apply_record())
@settings(max_examples=100)
def test_not_duplicate_when_different(record: ApplyRecord):
    """
    **Feature: boss-auto-apply, Property 4: 去重检查正确性**
    **Validates: Requirements 3.1, 3.2**

    For any job with different job_id and different (company, title),
    is_duplicate should return false.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        store = ApplyRecordStore(Path(tmpdir) / "records.json")

        # 添加记录
        store.add_record(record)

        # 使用完全不同的信息检查应该返回 False
        assert store.is_duplicate("completely_different_id", "完全不同的公司", "完全不同的职位") is False


# ============================================================
# Property 5: 投递记录持久化
# **Validates: Requirements 3.3, 3.4**
# ============================================================


@given(record=valid_apply_record())
@settings(max_examples=100)
def test_record_persistence(record: ApplyRecord):
    """
    **Feature: boss-auto-apply, Property 5: 投递记录持久化**
    **Validates: Requirements 3.3, 3.4**

    For any ApplyRecord added to storage, querying by job_id
    should return the same record.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        records_path = Path(tmpdir) / "records.json"
        store = ApplyRecordStore(records_path)

        # 添加记录
        store.add_record(record)

        # 创建新的 store 实例（模拟重启）
        store2 = ApplyRecordStore(records_path)

        # 查询应该返回相同记录
        loaded_record = store2.get_record_by_job_id(record.job_id)
        assert loaded_record is not None
        assert loaded_record.job_id == record.job_id
        assert loaded_record.company == record.company
        assert loaded_record.title == record.title
        assert loaded_record.salary == record.salary
        assert loaded_record.match_score == record.match_score
        assert loaded_record.status == record.status


@given(records=st.lists(valid_apply_record(), min_size=1, max_size=10, unique_by=lambda r: r.job_id))
@settings(max_examples=50)
def test_multiple_records_persistence(records: list[ApplyRecord]):
    """
    **Feature: boss-auto-apply, Property 5: 投递记录持久化**
    **Validates: Requirements 3.3, 3.4**

    For any list of ApplyRecords added to storage,
    all records should be retrievable after reload.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        records_path = Path(tmpdir) / "records.json"
        store = ApplyRecordStore(records_path)

        # 添加所有记录
        for record in records:
            store.add_record(record)

        # 创建新的 store 实例
        store2 = ApplyRecordStore(records_path)

        # 验证所有记录都能查询到
        for record in records:
            loaded = store2.get_record_by_job_id(record.job_id)
            assert loaded is not None
            assert loaded.job_id == record.job_id


# ============================================================
# Property 6: 每日计数准确性
# **Validates: Requirements 4.2, 4.4**
# ============================================================


@given(
    today_count=st.integers(min_value=0, max_value=10),
    yesterday_count=st.integers(min_value=0, max_value=10),
    older_count=st.integers(min_value=0, max_value=10),
)
@settings(max_examples=100)
def test_today_count_accuracy(today_count: int, yesterday_count: int, older_count: int):
    """
    **Feature: boss-auto-apply, Property 6: 每日计数准确性**
    **Validates: Requirements 4.2, 4.4**

    For any set of ApplyRecords with various dates,
    get_today_count should return exactly the count of records with today's date.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        store = ApplyRecordStore(Path(tmpdir) / "records.json")

        today = date.today()
        yesterday = today - timedelta(days=1)
        older = today - timedelta(days=7)

        # 添加今天的记录
        for i in range(today_count):
            record = ApplyRecord(
                job_id=f"today_{i}",
                company=f"公司_{i}",
                title="职位",
                salary="20K",
                match_score=80,
                applied_at=datetime.combine(today, datetime.min.time().replace(hour=10)),
                status="applied",
            )
            store.add_record(record)

        # 添加昨天的记录
        for i in range(yesterday_count):
            record = ApplyRecord(
                job_id=f"yesterday_{i}",
                company=f"昨天公司_{i}",
                title="职位",
                salary="20K",
                match_score=80,
                applied_at=datetime.combine(yesterday, datetime.min.time().replace(hour=10)),
                status="applied",
            )
            store.add_record(record)

        # 添加更早的记录
        for i in range(older_count):
            record = ApplyRecord(
                job_id=f"older_{i}",
                company=f"旧公司_{i}",
                title="职位",
                salary="20K",
                match_score=80,
                applied_at=datetime.combine(older, datetime.min.time().replace(hour=10)),
                status="applied",
            )
            store.add_record(record)

        # 验证今日计数
        assert store.get_today_count() == today_count


@given(
    applied_count=st.integers(min_value=0, max_value=10),
    skipped_count=st.integers(min_value=0, max_value=10),
)
@settings(max_examples=100, deadline=None)
def test_today_count_by_status(applied_count: int, skipped_count: int):
    """
    **Feature: boss-auto-apply, Property 6: 每日计数准确性**
    **Validates: Requirements 4.2, 4.4**

    For any set of today's ApplyRecords with different statuses,
    get_today_count with status filter should return correct count.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        store = ApplyRecordStore(Path(tmpdir) / "records.json")

        today = date.today()

        # 添加 applied 记录
        for i in range(applied_count):
            record = ApplyRecord(
                job_id=f"applied_{i}",
                company=f"公司_{i}",
                title="职位",
                salary="20K",
                match_score=80,
                applied_at=datetime.combine(today, datetime.min.time().replace(hour=10)),
                status="applied",
            )
            store.add_record(record)

        # 添加 skipped 记录
        for i in range(skipped_count):
            record = ApplyRecord(
                job_id=f"skipped_{i}",
                company=f"跳过公司_{i}",
                title="职位",
                salary="20K",
                match_score=40,
                applied_at=datetime.combine(today, datetime.min.time().replace(hour=10)),
                status="skipped",
                skip_reason="匹配度低",
            )
            store.add_record(record)

        # 验证按状态计数
        assert store.get_today_count(status="applied") == applied_count
        assert store.get_today_count(status="skipped") == skipped_count
        assert store.get_today_count() == applied_count + skipped_count
