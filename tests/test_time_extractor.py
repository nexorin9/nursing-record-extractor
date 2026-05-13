"""
时间表达式提取模块测试
"""
import pytest
from datetime import datetime, timedelta
from src.time_extractor import TimeExtractor, ExtractedTime


class TestTimeExtractor:
    """TimeExtractor 测试类"""

    @pytest.fixture
    def extractor(self):
        """创建 TimeExtractor 实例"""
        return TimeExtractor()

    def test_extract_absolute_datetime(self, extractor):
        """测试提取完整日期时间"""
        text = "2024-01-15 14:30 给予输液治疗"
        results = extractor.extract(text)
        datetime_results = [r for r in results if r.time_type == 'absolute']
        assert len(datetime_results) >= 1
        # 检查是否有包含日期时间的结果
        has_datetime = any('2024-01-15' in r.raw or '14:30' in r.raw for r in datetime_results)
        assert has_datetime

    def test_extract_absolute_time_only(self, extractor):
        """测试提取仅时间表达式"""
        text = "14:30 给予输液"
        results = extractor.extract(text)
        time_results = [r for r in results if 'time' in r.time_type or 'absolute' in r.time_type]
        assert len(time_results) >= 1

    def test_extract_natural_time_last_night(self, extractor):
        """测试自然语言时间：昨晚"""
        text = "昨晚翻身一次"
        results = extractor.extract(text)
        natural_results = [r for r in results if r.time_type == 'natural']
        assert len(natural_results) >= 1
        assert natural_results[0].raw == "昨晚"

    def test_extract_natural_time_this_morning(self, extractor):
        """测试自然语言时间：今晨"""
        text = "今晨测量生命体征"
        results = extractor.extract(text)
        natural_results = [r for r in results if r.time_type == 'natural']
        assert len(natural_results) >= 1

    def test_extract_relative_minutes_ago(self, extractor):
        """测试相对时间：X分钟前"""
        text = "30分钟前给予止痛药"
        results = extractor.extract(text)
        relative_results = [r for r in results if r.time_type == 'relative']
        assert len(relative_results) >= 1

    def test_extract_relative_hours_ago(self, extractor):
        """测试相对时间：X小时前"""
        text = "2小时前出现疼痛"
        results = extractor.extract(text)
        relative_results = [r for r in results if r.time_type == 'relative']
        assert len(relative_results) >= 1

    def test_extract_multiple_times(self, extractor):
        """测试提取多个时间表达式"""
        text = "昨晚翻身一次，今晨测量生命体征，30分钟前给予止痛药"
        results = extractor.extract(text)
        assert len(results) >= 3

    def test_sort_by_position(self, extractor):
        """测试结果按位置排序"""
        text = "2024-01-15 14:30 给予输液，30分钟前翻身"
        results = extractor.extract(text)
        positions = [r.start_pos for r in results]
        assert positions == sorted(positions)

    def test_empty_text(self, extractor):
        """测试空文本"""
        results = extractor.extract("")
        assert results == []

    def test_no_time_expression(self, extractor):
        """测试无时间表达的文本"""
        text = "患者一般情况良好，无特殊不适"
        results = extractor.extract(text)
        # 可能没有时间表达或只有自然语言相关
        # 只要不报错即可
        assert isinstance(results, list)

    def test_normalize_to_timestamp(self, extractor):
        """测试归一化为时间戳"""
        ts = extractor.normalize_to_timestamp("30分钟前")
        assert ts is not None
        assert isinstance(ts, datetime)

    def test_extract_with_base_time(self, extractor):
        """测试带基准时间的归一化"""
        base = datetime(2024, 1, 15, 12, 0, 0)
        text = "昨晚翻身"
        results = extractor.extract(text, base_time=base)
        natural_results = [r for r in results if r.time_type == 'natural']
        assert len(natural_results) >= 1

    def test_slash_date_format(self, extractor):
        """测试斜杠日期格式"""
        text = "患者于 2024/01/15 14:30 入院"
        results = extractor.extract(text)
        absolute_results = [r for r in results if r.time_type == 'absolute']
        assert len(absolute_results) >= 1

    def test_normalize_absolute_datetime(self, extractor):
        """测试归一化绝对日期时间"""
        normalized = extractor._normalize_absolute("2024-01-15 14:30", "datetime")
        assert normalized is not None
        assert normalized.year == 2024
        assert normalized.month == 1
        assert normalized.day == 15

    def test_normalize_relative_hours(self, extractor):
        """测试归一化相对时间（小时前）"""
        normalized = extractor._normalize_relative("2小时前", "hours_ago")
        assert normalized is not None
        # 应该是当前时间减去2小时
        now = datetime.now()
        diff = now - normalized
        assert 1.5 <= diff.total_seconds() / 3600 <= 2.5


if __name__ == '__main__':
    pytest.main([__file__, '-v'])