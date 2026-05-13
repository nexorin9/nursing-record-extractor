"""
护理行为覆盖率计算器
计算指定时间段内的护理行为覆盖率
"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime, timedelta

from .event_extractor import NursingEvent


@dataclass
class CoverageReport:
    """覆盖率报告数据结构"""
    start_time: datetime
    end_time: datetime
    total_hours: float
    coverages: Dict[str, 'EventCoverage'] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """转换为字典格式"""
        return {
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat(),
            'total_hours': round(self.total_hours, 2),
            'coverages': {k: v.to_dict() for k, v in self.coverages.items()}
        }


@dataclass
class EventCoverage:
    """单种护理行为的覆盖率"""
    event_type: str
    actual_count: int
    expected_count: float
    coverage_rate: float
    missing_flag: bool
    time_window: float
    details: List[Dict] = field(default_factory=list)

    def to_dict(self) -> Dict:
        """转换为字典格式"""
        return {
            'event_type': self.event_type,
            'actual_count': self.actual_count,
            'expected_count': round(self.expected_count, 2),
            'coverage_rate': round(self.coverage_rate, 4),
            'missing_flag': self.missing_flag,
            'time_window': self.time_window,
            'details': self.details
        }


class CoverageCalculator:
    """护理行为覆盖率计算器"""

    def __init__(self, time_window_config: Optional[Dict[str, float]] = None):
        """
        初始化覆盖率计算器

        Args:
            time_window_config: 时间窗口配置 {event_type: hours}
                                若为 None，则使用事件自带的 time_window
        """
        self._time_window_config = time_window_config or {}

    def calculate(
        self,
        start_time: datetime,
        end_time: datetime,
        events: List[NursingEvent],
        nursing_terms: Optional[Dict] = None
    ) -> CoverageReport:
        """
        计算护理行为覆盖率

        Args:
            start_time: 统计开始时间
            end_time: 统计结束时间
            events: 护理事件列表
            nursing_terms: 护理术语词典（包含 time_window 配置）

        Returns:
            覆盖率报告
        """
        # 计算总时长（小时）
        total_seconds = (end_time - start_time).total_seconds()
        total_hours = total_seconds / 3600

        report = CoverageReport(
            start_time=start_time,
            end_time=end_time,
            total_hours=total_hours
        )

        # 按事件类型分组统计
        event_groups: Dict[str, List[NursingEvent]] = {}
        for event in events:
            if event.event_type not in event_groups:
                event_groups[event.event_type] = []
            event_groups[event.event_type].append(event)

        # 获取所有事件类型
        all_event_types = set(event_groups.keys())

        # 如果提供了 nursing_terms，从中提取事件类型
        if nursing_terms:
            for event_type_data in nursing_terms.get('event_types', []):
                all_event_types.add(event_type_data['name'])

        # 计算每种事件类型的覆盖率
        for event_type in all_event_types:
            # 获取时间窗口
            time_window = self._get_time_window(event_type, nursing_terms)

            # 统计实际次数
            actual_events = event_groups.get(event_type, [])
            actual_count = len(actual_events)

            # 计算预期次数
            expected_count = total_hours / time_window if time_window > 0 else 0

            # 计算覆盖率
            coverage_rate = actual_count / expected_count if expected_count > 0 else 1.0 if actual_count > 0 else 0.0
            coverage_rate = min(coverage_rate, 1.0)  # 最高100%

            # 判断是否缺失
            missing_flag = actual_count < expected_count

            # 构建详情
            details = []
            for ev in actual_events:
                details.append({
                    'timestamp': ev.timestamp.isoformat() if ev.timestamp else None,
                    'raw_text': ev.raw_text,
                    'confidence': round(ev.confidence, 2),
                    'position': ev.position
                })

            coverage = EventCoverage(
                event_type=event_type,
                actual_count=actual_count,
                expected_count=expected_count,
                coverage_rate=coverage_rate,
                missing_flag=missing_flag,
                time_window=time_window,
                details=details
            )

            report.coverages[event_type] = coverage

        return report

    def _get_time_window(self, event_type: str, nursing_terms: Optional[Dict] = None) -> float:
        """
        获取事件类型的时间窗口

        Args:
            event_type: 事件类型
            nursing_terms: 护理术语词典

        Returns:
            时间窗口（小时）
        """
        # 优先使用配置的时间窗口
        if event_type in self._time_window_config:
            return self._time_window_config[event_type]

        # 从 nursing_terms 获取
        if nursing_terms:
            for event_type_data in nursing_terms.get('event_types', []):
                if event_type_data['name'] == event_type:
                    return event_type_data.get('time_window', 4)

        # 默认时间窗口
        default_windows = {
            '翻身': 2,
            '口腔护理': 8,
            '疼痛评估': 4,
            '输液': 1,
            '吸氧': 2,
            '导尿': 6,
            '血糖监测': 4,
            '生命体征': 4,
            '俯卧位通气': 2,
            '约束护理': 2
        }
        return default_windows.get(event_type, 4)

    def get_summary(self, report: CoverageReport) -> Dict:
        """
        获取覆盖率汇总信息

        Args:
            report: 覆盖率报告

        Returns:
            汇总字典
        """
        total_expected = sum(c.expected_count for c in report.coverages.values())
        total_actual = sum(c.actual_count for c in report.coverages.values())
        missing_types = [et for et, c in report.coverages.items() if c.missing_flag]

        return {
            'total_hours': round(report.total_hours, 2),
            'total_expected': round(total_expected, 2),
            'total_actual': total_actual,
            'overall_rate': round(total_actual / total_expected, 4) if total_expected > 0 else 0,
            'missing_types': missing_types,
            'missing_count': len(missing_types)
        }


def test():
    """简单测试函数"""
    from datetime import datetime
    from src.event_extractor import NursingEvent

    calculator = CoverageCalculator()

    # 创建测试事件
    now = datetime.now()
    events = [
        NursingEvent('翻身', now - timedelta(hours=3), '翻身一次', 0.9, 10, 20, ['翻身']),
        NursingEvent('翻身', now - timedelta(hours=1), '协助翻身', 0.85, 50, 60, ['翻身']),
        NursingEvent('口腔护理', now - timedelta(hours=6), '口腔护理', 0.9, 100, 115, ['口腔护理']),
        NursingEvent('生命体征', now - timedelta(hours=2), '测量体温36.5', 0.9, 200, 220, ['体温']),
    ]

    # 计算覆盖率（过去8小时）
    report = calculator.calculate(
        now - timedelta(hours=8),
        now,
        events
    )

    print(f"统计时段: {report.start_time} - {report.end_time}")
    print(f"总时长: {report.total_hours} 小时")
    print("\n各事件类型覆盖率:")
    for event_type, coverage in report.coverages.items():
        status = "未达标" if coverage.missing_flag else "达标"
        print(f"  {event_type}: {coverage.actual_count}/{coverage.expected_count:.1f} ({coverage.coverage_rate*100:.1f}%) - {status}")

    print("\n汇总:", calculator.get_summary(report))


if __name__ == '__main__':
    test()