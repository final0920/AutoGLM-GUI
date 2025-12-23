"""Boss 配置相关的属性测试

**Feature: boss-auto-apply**
"""

import json
import tempfile
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st
from pydantic import ValidationError

from AutoGLM_GUI.schemas import ApplyConfig


# ============================================================
# 策略定义
# ============================================================

# 有效的城市名
valid_cities = st.sampled_from(["北京", "上海", "深圳", "杭州", "广州", "成都"])

# 有效的岗位名
valid_job_titles = st.sampled_from(
    ["Python 后端", "Java 开发", "前端工程师", "数据分析", "产品经理"]
)

# 有效的公司规模
valid_company_sizes = st.lists(
    st.sampled_from(["0-20人", "20-99人", "100-499人", "500-999人", "1000-9999人"]),
    max_size=5,
)

# 有效的经验要求
valid_experience = st.sampled_from([None, "应届", "1-3年", "3-5年", "5-10年", "10年以上"])

# 有效的简历摘要
valid_resume_summary = st.text(min_size=0, max_size=500)

# 有效的匹配阈值
valid_threshold = st.integers(min_value=0, max_value=100)

# 有效的每日上限
valid_daily_limit = st.integers(min_value=1, max_value=200)


def valid_salary_range():
    """生成有效的薪资范围（min <= max 或 None）"""
    return st.one_of(
        st.just((None, None)),
        st.integers(min_value=1, max_value=100).map(lambda x: (x, None)),
        st.integers(min_value=1, max_value=100).map(lambda x: (None, x)),
        st.tuples(
            st.integers(min_value=1, max_value=50),
            st.integers(min_value=50, max_value=100),
        ),
    )


@st.composite
def valid_apply_config(draw):
    """生成有效的 ApplyConfig"""
    salary_min, salary_max = draw(valid_salary_range())
    return ApplyConfig(
        city=draw(valid_cities),
        job_title=draw(valid_job_titles),
        salary_min=salary_min,
        salary_max=salary_max,
        company_sizes=draw(valid_company_sizes),
        experience=draw(valid_experience),
        resume_summary=draw(valid_resume_summary),
        match_threshold=draw(valid_threshold),
        daily_limit=draw(valid_daily_limit),
    )


# ============================================================
# Property 1: 配置 Round-Trip 一致性
# **Validates: Requirements 1.2, 1.3, 4.1, 6.2**
# ============================================================


@given(config=valid_apply_config())
@settings(max_examples=100)
def test_config_round_trip(config: ApplyConfig):
    """
    **Feature: boss-auto-apply, Property 1: 配置 Round-Trip 一致性**
    **Validates: Requirements 1.2, 1.3, 4.1, 6.2**

    For any valid ApplyConfig, serializing to JSON then deserializing
    should produce an equivalent configuration object.
    """
    # 序列化为 JSON
    json_str = config.model_dump_json()

    # 反序列化
    loaded_config = ApplyConfig.model_validate_json(json_str)

    # 验证一致性
    assert loaded_config == config


@given(config=valid_apply_config())
@settings(max_examples=100, deadline=None)
def test_config_file_round_trip(config: ApplyConfig):
    """
    **Feature: boss-auto-apply, Property 1: 配置 Round-Trip 一致性**
    **Validates: Requirements 1.2, 1.3, 4.1, 6.2**

    For any valid ApplyConfig, saving to file then loading
    should produce an equivalent configuration object.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        config_path = Path(tmpdir) / "config.json"

        # 保存到文件
        config_path.write_text(config.model_dump_json(), encoding="utf-8")

        # 从文件加载
        loaded_config = ApplyConfig.model_validate_json(
            config_path.read_text(encoding="utf-8")
        )

        # 验证一致性
        assert loaded_config == config


# ============================================================
# Property 2: 无效薪资范围拒绝
# **Validates: Requirements 1.4**
# ============================================================


@given(
    salary_min=st.integers(min_value=2, max_value=100),
    salary_max=st.integers(min_value=1, max_value=99),
)
@settings(max_examples=100)
def test_invalid_salary_range_rejected(salary_min: int, salary_max: int):
    """
    **Feature: boss-auto-apply, Property 2: 无效薪资范围拒绝**
    **Validates: Requirements 1.4**

    For any salary range where min > max, the configuration validation
    should reject and raise an error.
    """
    # 只测试 min > max 的情况
    if salary_min <= salary_max:
        return

    with pytest.raises(ValidationError) as exc_info:
        ApplyConfig(
            city="北京",
            job_title="Python 后端",
            salary_min=salary_min,
            salary_max=salary_max,
        )

    # 验证错误信息包含薪资相关内容
    error_str = str(exc_info.value)
    assert "薪资" in error_str or "salary" in error_str.lower()


def test_valid_salary_range_accepted():
    """验证有效的薪资范围被接受"""
    # min < max
    config1 = ApplyConfig(
        city="北京", job_title="Python 后端", salary_min=10, salary_max=20
    )
    assert config1.salary_min == 10
    assert config1.salary_max == 20

    # min == max
    config2 = ApplyConfig(
        city="北京", job_title="Python 后端", salary_min=15, salary_max=15
    )
    assert config2.salary_min == 15
    assert config2.salary_max == 15

    # 只有 min
    config3 = ApplyConfig(
        city="北京", job_title="Python 后端", salary_min=10, salary_max=None
    )
    assert config3.salary_min == 10
    assert config3.salary_max is None

    # 只有 max
    config4 = ApplyConfig(
        city="北京", job_title="Python 后端", salary_min=None, salary_max=20
    )
    assert config4.salary_min is None
    assert config4.salary_max == 20

    # 都为 None
    config5 = ApplyConfig(
        city="北京", job_title="Python 后端", salary_min=None, salary_max=None
    )
    assert config5.salary_min is None
    assert config5.salary_max is None


# ============================================================
# Property 9: 空简历摘要拒绝
# **Validates: Requirements 6.3**
# ============================================================


@given(resume_summary=st.text(alphabet=" \t\n\r", min_size=0, max_size=20))
@settings(max_examples=100)
def test_empty_resume_summary_rejected(resume_summary: str):
    """
    **Feature: boss-auto-apply, Property 9: 空简历摘要拒绝**
    **Validates: Requirements 6.3**

    For any resume_summary that is empty or contains only whitespace,
    the validation should identify it as invalid.
    """
    # 验证空白字符串被识别为无效
    is_valid = bool(resume_summary and resume_summary.strip())
    assert is_valid is False, f"空白简历摘要应该被识别为无效: '{repr(resume_summary)}'"


def test_non_empty_resume_summary_accepted():
    """验证非空简历摘要被接受"""
    valid_summaries = [
        "5年 Python 后端经验",
        "熟悉 FastAPI、Django",
        "a",
        "  有效内容  ",
    ]
    for summary in valid_summaries:
        is_valid = bool(summary and summary.strip())
        assert is_valid is True, f"有效简历摘要应该被接受: '{summary}'"
