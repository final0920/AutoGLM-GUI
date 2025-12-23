"""Boss 直聘自动投递 Agent"""

import asyncio
import json
import re
from datetime import datetime
from typing import Callable

from AutoGLM_GUI.boss.record_store import ApplyRecordStore
from AutoGLM_GUI.logger import logger
from AutoGLM_GUI.schemas import (
    ApplyConfig,
    ApplyProgress,
    ApplyRecord,
    ApplyResult,
    JobInfo,
    MatchResult,
)
from phone_agent import PhoneAgent
from phone_agent.model.client import MessageBuilder


class BossAgent:
    """Boss 直聘自动投递 Agent"""

    BOSS_PACKAGE = "com.hpbr.bosszhipin"

    def __init__(
        self,
        phone_agent: PhoneAgent,
        config: ApplyConfig,
        record_store: ApplyRecordStore,
        progress_callback: Callable[[ApplyProgress], None] | None = None,
    ):
        self.phone_agent = phone_agent
        self.config = config
        self.record_store = record_store
        self.progress_callback = progress_callback

        self._running = False
        self._result = ApplyResult()

    async def run_auto_apply(self) -> ApplyResult:
        """执行自动投递流程"""
        self._running = True
        self._result = ApplyResult()

        # 检查今日已投递数量
        today_count = self.record_store.get_today_count(status="applied")
        if today_count >= self.config.daily_limit:
            self._result.stopped_reason = "已达到每日投递上限"
            logger.info(f"已达到每日上限 {self.config.daily_limit}，停止投递")
            return self._result

        logger.info(f"开始自动投递，今日已投递 {today_count}/{self.config.daily_limit}")

        try:
            # 1. 打开 Boss 直聘并搜索职位
            await self._open_boss_and_search()

            # 2. 遍历职位列表
            while self._running:
                # 检查每日上限
                if self.record_store.get_today_count(status="applied") >= self.config.daily_limit:
                    self._result.stopped_reason = "已达到每日投递上限"
                    break

                # 获取当前职位信息
                job = await self._extract_current_job()
                if not job:
                    # 尝试滑动到下一个职位
                    if not await self._scroll_to_next_job():
                        self._result.stopped_reason = "没有更多职位"
                        break
                    continue

                self._result.scanned_count += 1
                self._notify_progress(job)

                # 分析匹配度
                jd_text = await self._extract_jd()
                match_result = await self.analyze_jd_match(jd_text)

                # 决策是否投递
                should_apply, reason = self.should_apply(job, match_result.score)

                if should_apply:
                    # 执行投递
                    success = await self._do_apply()
                    if success:
                        self._result.applied_count += 1
                        self._add_record(job, match_result.score, True, None)
                        logger.info(f"投递成功: {job.company} - {job.title}")
                    else:
                        self._result.skipped_count += 1
                        self._add_record(job, match_result.score, False, "投递操作失败")
                else:
                    self._result.skipped_count += 1
                    self._add_record(job, match_result.score, False, reason)
                    logger.info(f"跳过: {job.company} - {job.title}, 原因: {reason}")

                # 返回列表并滑动到下一个
                await self._back_to_list()
                await self._scroll_to_next_job()

                # 短暂延迟，避免操作过快
                await asyncio.sleep(1)

        except Exception as e:
            logger.error(f"投递过程出错: {e}")
            self._result.stopped_reason = str(e)
        finally:
            self._running = False

        return self._result

    def stop(self) -> None:
        """停止投递"""
        self._running = False
        self._result.stopped_reason = "用户手动停止"
        logger.info("用户停止投递")

    @property
    def is_running(self) -> bool:
        """是否正在运行"""
        return self._running

    @property
    def result(self) -> ApplyResult:
        """获取当前结果"""
        return self._result

    async def analyze_jd_match(self, jd_text: str) -> MatchResult:
        """
        AI 分析 JD 匹配度

        Args:
            jd_text: 职位描述文本

        Returns:
            匹配分析结果
        """
        prompt = f"""请分析以下职位描述与候选人简历的匹配度。

## 候选人简历摘要
{self.config.resume_summary}

## 职位描述
{jd_text}

请返回 JSON 格式（只返回 JSON，不要其他内容）：
{{
    "score": 0-100 的匹配分数,
    "reason": "匹配/不匹配的主要原因",
    "highlights": ["匹配亮点1", "匹配亮点2"],
    "concerns": ["不匹配点1", "不匹配点2"]
}}
"""
        try:
            messages = [
                MessageBuilder.create_system_message("你是一个专业的招聘匹配分析助手，请根据简历和职位描述分析匹配度。"),
                MessageBuilder.create_user_message(text=prompt),
            ]
            response = self.phone_agent.model_client.request(messages)

            # 解析 JSON 响应
            content = response.raw_content.strip()
            # 尝试提取 JSON
            json_match = re.search(r"\{[\s\S]*\}", content)
            if json_match:
                data = json.loads(json_match.group())
                return MatchResult(
                    score=int(data.get("score", 50)),
                    reason=data.get("reason", ""),
                    highlights=data.get("highlights", []),
                    concerns=data.get("concerns", []),
                )
            else:
                logger.warning(f"无法解析 LLM 响应: {content[:200]}")
                return MatchResult(score=50, reason="响应解析失败", highlights=[], concerns=[])
        except Exception as e:
            logger.warning(f"JD 匹配分析失败: {e}，使用默认分数")
            return MatchResult(score=50, reason="分析失败，使用默认分数", highlights=[], concerns=[])

    def should_apply(self, job: JobInfo, match_score: int) -> tuple[bool, str]:
        """
        判断是否应该投递

        Args:
            job: 职位信息
            match_score: 匹配分数

        Returns:
            (是否投递, 原因)
        """
        # 检查是否重复
        if self.record_store.is_duplicate(job.job_id, job.company, job.title):
            return False, "重复投递"

        # 检查匹配分数
        if match_score < self.config.match_threshold:
            return False, f"匹配度 {match_score} 低于阈值 {self.config.match_threshold}"

        # 检查每日上限
        today_applied = self.record_store.get_today_count(status="applied")
        if today_applied >= self.config.daily_limit:
            return False, "已达到每日投递上限"

        return True, "符合条件"

    def _notify_progress(self, current_job: JobInfo | None = None) -> None:
        """通知进度更新"""
        if self.progress_callback:
            progress = ApplyProgress(
                scanned_count=self._result.scanned_count,
                applied_count=self._result.applied_count,
                skipped_count=self._result.skipped_count,
                current_job=current_job,
                status="running" if self._running else "stopped",
            )
            self.progress_callback(progress)

    def _add_record(self, job: JobInfo, match_score: int, applied: bool, skip_reason: str | None) -> None:
        """添加投递记录"""
        record = ApplyRecord(
            job_id=job.job_id,
            company=job.company,
            title=job.title,
            salary=job.salary,
            match_score=match_score,
            applied_at=datetime.now(),
            status="applied" if applied else "skipped",
            skip_reason=skip_reason,
        )
        self.record_store.add_record(record)


    # ========== 手机操作方法 ==========

    async def _open_boss_and_search(self) -> None:
        """打开 Boss 直聘并搜索职位"""
        # 构建搜索任务
        search_conditions = []
        if self.config.city:
            search_conditions.append(f"城市: {self.config.city}")
        if self.config.position:
            search_conditions.append(f"岗位: {self.config.position}")
        if self.config.salary_min or self.config.salary_max:
            salary = f"{self.config.salary_min or 0}-{self.config.salary_max or '不限'}K"
            search_conditions.append(f"薪资: {salary}")
        if self.config.experience:
            search_conditions.append(f"经验: {self.config.experience}")
        if self.config.company_scale:
            search_conditions.append(f"公司规模: {self.config.company_scale}")

        conditions_text = "，".join(search_conditions) if search_conditions else "默认条件"
        task = f"打开 Boss 直聘 App，搜索职位，筛选条件：{conditions_text}，然后进入职位列表"

        logger.info(f"执行任务: {task}")
        self.phone_agent.reset()
        result = self.phone_agent.run(task)
        logger.info(f"搜索完成: {result}")

    async def _extract_current_job(self) -> JobInfo | None:
        """从当前屏幕提取职位信息"""
        task = """分析当前屏幕上的职位信息，返回 JSON 格式：
{
    "job_id": "职位唯一标识（可以用公司名+职位名组合）",
    "company": "公司名称",
    "title": "职位名称",
    "salary": "薪资范围",
    "location": "工作地点",
    "experience": "经验要求"
}
如果当前不是职位详情页或职位列表，返回 null"""

        try:
            self.phone_agent.reset()
            result = self.phone_agent.step(task)

            if not result.success or not result.message:
                return None

            # 解析返回的 JSON
            json_match = re.search(r"\{[\s\S]*\}", result.message)
            if json_match:
                data = json.loads(json_match.group())
                if data and data.get("company"):
                    return JobInfo(
                        job_id=data.get("job_id", f"{data['company']}_{data.get('title', '')}"),
                        company=data["company"],
                        title=data.get("title", ""),
                        salary=data.get("salary", ""),
                        location=data.get("location", ""),
                        experience=data.get("experience", ""),
                    )
        except Exception as e:
            logger.warning(f"提取职位信息失败: {e}")

        return None

    async def _extract_jd(self) -> str:
        """提取当前职位的 JD 描述"""
        task = "点击进入职位详情页，然后提取完整的职位描述（JD）文本内容"

        try:
            self.phone_agent.reset()
            result = self.phone_agent.run(task)
            return result if result else ""
        except Exception as e:
            logger.warning(f"提取 JD 失败: {e}")
            return ""

    async def _do_apply(self) -> bool:
        """执行投递操作"""
        task = "点击'立即沟通'或'投递简历'按钮，完成投递操作"

        try:
            self.phone_agent.reset()
            result = self.phone_agent.run(task)
            # 检查是否成功
            return "成功" in result or "完成" in result or "已发送" in result
        except Exception as e:
            logger.warning(f"投递操作失败: {e}")
            return False

    async def _back_to_list(self) -> None:
        """返回职位列表"""
        task = "返回到职位列表页面"

        try:
            self.phone_agent.reset()
            self.phone_agent.run(task)
        except Exception as e:
            logger.warning(f"返回列表失败: {e}")

    async def _scroll_to_next_job(self) -> bool:
        """滑动到下一个职位"""
        task = "向下滑动屏幕，显示下一个职位"

        try:
            self.phone_agent.reset()
            result = self.phone_agent.step(task)
            return result.success
        except Exception as e:
            logger.warning(f"滑动失败: {e}")
            return False
