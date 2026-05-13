"""
测试护理行为覆盖率计算器
"""
import pytest
from datetime import datetime, timedelta

from src.coverage_calculator import CoverageCalculator, CoverageReport, EventCoverage
from src.event_extractor import NursingEvent


class TestCoverageCalculator:
    """CoverageCalculator 测试类"""

    @pytest.fixture
    def calculator(self):
        """创建计算器实例"""
        return CoverageCalculator()

    @pytest.fixture
    def sample_events(self):
        """创建样本护理事件"""
        now = datetime.now()
        return [
            NursingEvent('翻身', now - timedelta(hours=3), '翻身一次', 0.9, 10, 20, ['翻身']),
            NursingEvent('翻身', now - timedelta(hours=1), '协助翻身', 0.85, 50, 60, ['翻身']),
            NursingEvent('口腔护理', now - timedelta(hours=6), '口腔护理完成', 0.9, 100, 115, ['口腔护理']),
            NursingEvent('生命体征', now - timedelta(hours=2), '测量体温36.5', 0.9, 200, 220, ['体温']),
            NursingEvent('输液', now - timedelta(minutes=30), '开始输液', 0.95, 300, 310, ['输液']),
        ]

    def test_calculate_basic(self, calculator, sample_events):
        """测试基本覆盖率计算"""
        now = datetime.now()
        start_time = now - timedelta(hours=8)
        end_time = now

        report = calculator.calculate(start_time, end_time, sample_events)

        assert isinstance(report, CoverageReport)
        assert report.start_time == start_time
        assert report.end_time == end_time
        assert report.total_hours == 8.0

    def test_calculate_with_events(self, calculator, sample_events):
        """测试有事件时的覆盖率计算"""
        now = datetime.now()
        report = calculator.calculate(
            now - timedelta(hours=8),
            now,
            sample_events
        )

        # 翻身：2次，预期 8/2=4 次，未达标
        翻身_coverage = report.coverages.get('翻身')
        assert 翻身_coverage is not None
        assert 翻身_coverage.actual_count == 2
        assert 翻身_coverage.expected_count == 4.0
        assert 翻身_coverage.missing_flag is True

    def test_empty_events(self, calculator):
        """测试空事件列表"""
        now = datetime.now()
        report = calculator.calculate(
            now - timedelta(hours=4),
            now,
            []
        )

        # 应该有默认的事件类型覆盖率
        # 所有事件实际计数为0，预期计数大于0，missing_flag 为 True
        for event_type, coverage in report.coverages.items():
            assert coverage.actual_count == 0
            assert coverage.expected_count > 0
            assert coverage.missing_flag is True

    def test_coverage_rate_calculation(self, calculator):
        """测试覆盖率计算"""
        now = datetime.now()
        events = [
            NursingEvent('输液', now - timedelta(hours=2), '输液', 0.9, 0, 10, ['输液']),
            NursingEvent('输液', now - timedelta(hours=1), '输液', 0.9, 20, 30, ['输液']),
        ]

        report = calculator.calculate(
            now - timedelta(hours=4),
            now,
            events
        )

        输液_coverage = report.coverages.get('输液')
        assert 输液_coverage is not None
        # 4小时，每1小时1次，预期4次
        assert 输液_coverage.expected_count == 4.0
        assert 输液_coverage.actual_count == 2
        assert 输液_coverage.coverage_rate == 0.5

    def test_time_window_from_nursing_terms(self, calculator):
        """测试从 nursing_terms 获取时间窗口"""
        now = datetime.now()
        events = [NursingEvent('翻身', now - timedelta(hours=1), '翻身', 0.9, 0, 10, ['翻身'])]

        nursing_terms = {
            'event_types': [
                {'name': '翻身', 'time_window': 3}  # 3小时时间窗口
            ]
        }

        report = calculator.calculate(
            now - timedelta(hours=6),
            now,
            events,
            nursing_terms
        )

        翻身_coverage = report.coverages.get('翻身')
        assert 翻身_coverage is not None
        assert 翻身_coverage.time_window == 3
        assert 翻身_coverage.expected_count == pytest.approx(2.0, rel=0.01)

    def test_report_to_dict(self, calculator, sample_events):
        """测试报告转字典"""
        now = datetime.now()
        report = calculator.calculate(
            now - timedelta(hours=4),
            now,
            sample_events
        )

        report_dict = report.to_dict()

        assert 'start_time' in report_dict
        assert 'end_time' in report_dict
        assert 'total_hours' in report_dict
        assert 'coverages' in report_dict

    def test_get_summary(self, calculator, sample_events):
        """测试汇总信息"""
        now = datetime.now()
        report = calculator.calculate(
            now - timedelta(hours=4),
            now,
            sample_events
        )

        summary = calculator.get_summary(report)

        assert 'total_hours' in summary
        assert 'total_expected' in summary
        assert 'total_actual' in summary
        assert 'overall_rate' in summary
        assert 'missing_types' in summary
        assert 'missing_count' in summary

    def test_custom_time_window_config(self):
        """测试自定义时间窗口配置"""
        config = {
            '翻身': 3,  # 3小时
            '输液': 2,  # 2小时
        }
        calculator = CoverageCalculator(time_window_config=config)

        now = datetime.now()
        events = [NursingEvent('翻身', now - timedelta(hours=1), '翻身', 0.9, 0, 10, ['翻身'])]

        report = calculator.calculate(
            now - timedelta(hours=6),
            now,
            events
        )

        翻身_coverage = report.coverages.get('翻身')
        assert 翻身_coverage.time_window == 3

    def test_event_coverage_to_dict(self):
        """测试 EventCoverage 转字典"""
        coverage = EventCoverage(
            event_type='测试',
            actual_count=2,
            expected_count=4.0,
            coverage_rate=0.5,
            missing_flag=True,
            time_window=2,
            details=[{'timestamp': '2024-01-01T10:00:00', 'raw_text': '测试事件'}]
        )

        coverage_dict = coverage.to_dict()

        assert coverage_dict['event_type'] == '测试'
        assert coverage_dict['actual_count'] == 2
        assert coverage_dict['expected_count'] == 4.0
        assert coverage_dict['coverage_rate'] == 0.5
        assert coverage_dict['missing_flag'] is True
        assert coverage_dict['time_window'] == 2

    def test_short_time_range(self, calculator):
        """测试短时间段（不足一个时间窗口）"""
        now = datetime.now()
        events = [NursingEvent('翻身', now - timedelta(minutes=30), '翻身', 0.9, 0, 10, ['翻身'])]

        report = calculator.calculate(
            now - timedelta(minutes=90),
            now,
            events
        )

        翻身_coverage = report.coverages.get('翻身')
        assert 翻身_coverage is not None
        # 1.5小时 / 2小时 = 0.75 次预期
        assert 翻身_coverage.actual_count == 1

    def test_100_percent_coverage(self, calculator):
        """测试100%覆盖率情况"""
        now = datetime.now()
        events = [
            NursingEvent('输液', now - timedelta(hours=1), '输液1', 0.9, 0, 10, ['输液']),
            NursingEvent('输液', now - timedelta(hours=0), '输液2', 0.9, 20, 30, ['输液']),
        ]

        report = calculator.calculate(
            now - timedelta(hours=2),
            now,
            events
        )

        输液_coverage = report.coverages.get('输液')
        assert 输液_coverage is not None
        # 2小时，输液时间窗口1小时，预期2次，实际2次
        assert 输液_coverage.actual_count == 2
        assert 输液_coverage.expected_count == 2.0
        assert 输液_coverage.coverage_rate == 1.0
        assert 输液_coverage.missing_flag is False


if __name__ == '__main__':
    pytest.main([__file__, '-v'])