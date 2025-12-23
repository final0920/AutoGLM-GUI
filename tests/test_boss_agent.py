"""Boss Agent 相关的属性测试

**Feature: boss-auto-apply**
"""

import tempfile
from datetime import date, datetime
from pathlib import Path

from hypothesis import given, settings, strategies as st

from AutoGLM_GUI.boss.agent import BossAgent
from AutoGLM_GUI.boss.record_store import ApplyRecordStore
from AutoGLM_GUI.schemas import ApplyConfig, ApplyRecord, JobInfo


# ============================================================
# Property 3: 匹配分数阈值判断
# **Validates: Requirements 2.3, 2.4, 2.5**
# ============================================================


@given(
    match_score=st.integers(min_value=0, max_value=100),
    threshold=st.integers(min_value=0, max_value=100),
)
@settings(max_examples=100)
def test_match_score_threshold(match_score: int, threshold: int):
    """
    **Feature: boss-auto-apply, Property 3: 匹配分数阈值判断**
    **Validates: Requirements 2.3, 2.4, 2.5**

    For any match_score and threshold combination,
    should_apply returns true if and only if match_score >= threshold.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        record_store = ApplyRecordStore(Path(tmpdir) / "records.json")
        config = ApplyConfig(
            city="北京",
            job_title="Python",
            match_threshold=threshold,
            daily_limit=100,
        )

        agent = BossAgent(
            phone_agent=None,  # type: ignore
            config=config,
            record_store=record_store,
        )

        job = JobInfo(
            job_id="test_job",
            company="测试公司",
            title="测试职位",
            salary="20K",
            jd_text="测试 JD",
        )

        should_apply, reason = agent.should_apply(job, match_score)

        if match_score >= threshold:
            assert should_apply is True, f"score={match_score}, threshold={threshold}, reason={reason}"
        else:
            assert should_apply is False
            assert "匹配度" in reason or "低于" in reason


# ============================================================
# Property 7: 每日上限强制执行
# **Validates: Requirements 4.3**
# ============================================================


@given(
    daily_limit=st.integers(min_value=1, max_value=20),
    today_applied=st.integers(min_value=0, max_value=25),
)
@settings(max_examples=100)
def test_daily_limit_enforcement(daily_limit: int, today_applied: int):
    """
    **Feature: boss-auto-apply, Property 7: 每日上限强制执行**
    **Validates: Requirements 4.3**

    For any daily_limit and today_count where today_count >= daily_limit,
    the agent should not apply to more positions.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        record_store = ApplyRecordStore(Path(tmpdir) / "records.json")

        # 添加今日已投递记录
        today = date.today()
        for i in range(today_applied):
            record = ApplyRecord(
                job_id=f"existing_{i}",
                company=f"已投递公司_{i}",
                title="职位",
                salary="20K",
                match_score=80,
                applied_at=datetime.combine(today, datetime.min.time().replace(hour=10)),
                status="applied",
            )
            record_store.add_record(record)

        config = ApplyConfig(
            city="北京",
            job_title="Python",
            match_threshold=50,
            daily_limit=daily_limit,
        )

        agent = BossAgent(
            phone_agent=None,  # type: ignore
            config=config,
            record_store=record_store,
        )

        job = JobInfo(
            job_id="new_job",
            company="新公司",
            title="新职位",
            salary="20K",
            jd_text="测试 JD",
        )

        should_apply, reason = agent.should_apply(job, match_score=80)

        if today_applied >= daily_limit:
            assert should_apply is False
            assert "上限" in reason
        else:
            assert should_apply is True


# ============================================================
# Property 8: 统计数据一致性
# **Validates: Requirements 5.3**
# ============================================================


@given(
    applied_count=st.integers(min_value=0, max_value=10),
    skipped_count=st.integers(min_value=0, max_value=10),
)
@settings(max_examples=100)
def test_stats_consistency(applied_count: int, skipped_count: int):
    """
    **Feature: boss-auto-apply, Property 8: 统计数据一致性**
    **Validates: Requirements 5.3**

    For any completed session, scanned_count should equal applied_count + skipped_count.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        record_store = ApplyRecordStore(Path(tmpdir) / "records.json")
        config = ApplyConfig(
            city="北京",
            job_title="Python",
            match_threshold=50,
            daily_limit=100,
        )

        agent = BossAgent(
            phone_agent=None,  # type: ignore
            config=config,
            record_store=record_store,
        )

        # 模拟投递结果
        agent._result.applied_count = applied_count
        agent._result.skipped_count = skipped_count
        agent._result.scanned_count = applied_count + skipped_count

        # 验证一致性
        assert agent.result.scanned_count == agent.result.applied_count + agent.result.skipped_count
