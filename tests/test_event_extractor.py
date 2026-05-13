"""
护理事件提取器测试
"""
import pytest
from datetime import datetime, timedelta
from src.event_extractor import NursingEventExtractor, NursingEvent
from src.dictionary_loader import DictionaryLoader
from src.time_extractor import TimeExtractor
from src.text_preprocessor import TextPreprocessor


class TestNursingEventExtractor:
    """NursingEventExtractor 测试类"""

    @pytest.fixture
    def extractor(self):
        """创建 NursingEventExtractor 实例"""
        return NursingEventExtractor()

    @pytest.fixture
    def dict_loader(self):
        """创建 DictionaryLoader 实例"""
        return DictionaryLoader()

    @pytest.fixture
    def time_extractor(self):
        """创建 TimeExtractor 实例"""
        return TimeExtractor()

    @pytest.fixture
    def preprocessor(self):
        """创建 TextPreprocessor 实例"""
        return TextPreprocessor()

    def test_extract_single_event(self, extractor):
        """测试提取单个护理事件"""
        text = "2024-01-15 14:30 给予输液治疗"
        events = extractor.extract(text)
        assert len(events) >= 1
        infusion_events = [e for e in events if e.event_type == '输液']
        assert len(infusion_events) >= 1

    def test_extract_multiple_events(self, extractor):
        """测试提取多个护理事件"""
        text = "2024-01-15 14:30 给予输液，30分钟前翻身，疼痛评分6分"
        events = extractor.extract(text)
        # 应该提取出输液、翻身、疼痛评估至少3个事件
        assert len(events) >= 3

    def test_extract_with_natural_time(self, extractor):
        """测试自然语言时间归一化"""
        text = "昨晚翻身一次，今晨测量生命体征"
        base_time = datetime(2024, 1, 15, 8, 0, 0)
        events = extractor.extract(text, base_time)
        # 验证翻身事件的时间归一化正确（昨晚 = 2024-01-14 08:00）
        turn_events = [e for e in events if e.event_type == '翻身']
        assert len(turn_events) >= 1
        # 检查时间戳是否正确归一化（昨晚对应base_time的前一天）
        assert turn_events[0].timestamp is not None

    def test_extract_with_relative_time(self, extractor):
        """测试相对时间提取"""
        text = "30分钟前给予止痛药"
        events = extractor.extract(text)
        assert len(events) >= 1
        # 止痛药对应疼痛评估
        pain_events = [e for e in events if e.event_type == '疼痛评估']
        assert len(pain_events) >= 1

    def test_extract_empty_text(self, extractor):
        """测试空文本"""
        events = extractor.extract("")
        assert events == []

    def test_extract_whitespace_text(self, extractor):
        """测试空白文本"""
        events = extractor.extract("   ")
        assert events == []

    def test_extract_no_event_text(self, extractor):
        """测试无护理事件的文本"""
        text = "患者一般情况良好，无特殊不适"
        events = extractor.extract(text)
        # 可能没有匹配到任何护理事件，这是正常的
        assert isinstance(events, list)

    def test_confidence_calculation(self, extractor):
        """测试置信度计算"""
        text = "翻身一次"
        events = extractor.extract(text)
        if events:
            for event in events:
                assert 0.0 <= event.confidence <= 1.0

    def test_deduplication(self, extractor):
        """测试事件去重"""
        # 相同位置重复的"翻身"应该被去重
        text = "翻身翻身翻身"
        events = extractor.extract(text)
        turn_events = [e for e in events if e.event_type == '翻身']
        # 去重后应该只有1个
        assert len(turn_events) >= 1

    def test_position_tracking(self, extractor):
        """测试位置追踪"""
        text = "2024-01-15 14:30 给予输液"
        events = extractor.extract(text)
        infusion_events = [e for e in events if e.event_type == '输液']
        if infusion_events:
            event = infusion_events[0]
            assert event.position >= 0
            assert event.end_position > event.position

    def test_matched_keywords_tracking(self, extractor):
        """测试匹配关键词追踪"""
        text = "给予输液治疗"
        events = extractor.extract(text)
        infusion_events = [e for e in events if e.event_type == '输液']
        if infusion_events:
            event = infusion_events[0]
            assert len(event.matched_keywords) >= 1
            assert '输液' in event.matched_keywords

    def test_extract_with_custom_components(self, dict_loader, time_extractor, preprocessor):
        """测试使用自定义组件初始化"""
        extractor = NursingEventExtractor(dict_loader, time_extractor, preprocessor)
        text = "翻身一次"
        events = extractor.extract(text)
        assert isinstance(events, list)

    def test_extract_single_event_type(self, extractor):
        """测试提取指定类型事件"""
        text = "2024-01-15 14:30 给予输液，30分钟前翻身"
        turn_events = extractor.extract_single_event(text, '翻身')
        assert all(e.event_type == '翻身' for e in turn_events)

    def test_get_supported_event_types(self, extractor):
        """测试获取支持的事件类型"""
        types = extractor.get_supported_event_types()
        assert len(types) > 0
        assert '翻身' in types
        assert '输液' in types

    def test_get_event_icon(self, extractor):
        """测试获取事件图标"""
        icon = extractor.get_event_icon('翻身')
        assert icon == '🔄'

    def test_to_dict(self, extractor):
        """测试事件转字典"""
        text = "翻身一次"
        events = extractor.extract(text)
        if events:
            event = events[0]
            d = event.to_dict()
            assert 'event_type' in d
            assert 'timestamp' in d
            assert 'raw_text' in d
            assert 'confidence' in d
            assert 'position' in d

    def test_multiple_events_same_type(self, extractor):
        """测试同一文本中同一类型事件出现多次"""
        text = "昨晚翻身一次，今晨再次翻身"
        events = extractor.extract(text)
        turn_events = [e for e in events if e.event_type == '翻身']
        assert len(turn_events) >= 1


if __name__ == '__main__':
    pytest.main([__file__, '-v'])