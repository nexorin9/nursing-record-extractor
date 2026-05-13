"""
测试护理术语词典加载器
"""
import pytest
import os
from pathlib import Path

from src.dictionary_loader import DictionaryLoader


@pytest.fixture
def dict_loader():
    """创建词典加载器实例"""
    yaml_path = Path(__file__).parent.parent / "data" / "nursing_terms.yaml"
    loader = DictionaryLoader(str(yaml_path))
    return loader


@pytest.fixture
def default_loader():
    """创建使用默认词典的加载器实例"""
    loader = DictionaryLoader()
    return loader


class TestDictionaryLoader:
    """DictionaryLoader 测试类"""

    def test_load_yaml_success(self, dict_loader):
        """测试 YAML 文件加载成功"""
        result = dict_loader.load_yaml()
        assert result is True
        assert dict_loader.is_loaded() is True

    def test_get_all_event_types(self, dict_loader):
        """测试获取所有事件类型"""
        dict_loader.load_yaml()
        event_types = dict_loader.get_all_event_types()
        assert len(event_types) >= 10  # 至少10种事件类型
        assert "翻身" in event_types
        assert "口腔护理" in event_types
        assert "输液" in event_types

    def test_get_event_keywords(self, dict_loader):
        """测试获取事件关键词"""
        dict_loader.load_yaml()
        keywords = dict_loader.get_event_keywords("翻身")
        assert "翻身" in keywords
        assert "2h翻身" in keywords
        assert "Q2h" in keywords

    def test_get_event_info(self, dict_loader):
        """测试获取事件完整信息"""
        dict_loader.load_yaml()
        info = dict_loader.get_event_info("翻身")
        assert info is not None
        assert info['name'] == "翻身"
        assert info['time_window'] == 2
        assert info['icon'] == "🔄"

    def test_is_match(self, dict_loader):
        """测试关键词匹配"""
        dict_loader.load_yaml()
        assert dict_loader.is_match("翻身", "翻身") is True
        assert dict_loader.is_match("Q2h", "翻身") is True
        assert dict_loader.is_match("输液", "输液") is True
        assert dict_loader.is_match("未知词", "翻身") is False

    def test_find_matching_events(self, dict_loader):
        """测试查找匹配的事件类型"""
        dict_loader.load_yaml()
        matches = dict_loader.find_matching_events("翻身")
        assert "翻身" in matches

    def test_get_time_window(self, dict_loader):
        """测试获取时间窗口"""
        dict_loader.load_yaml()
        assert dict_loader.get_time_window("翻身") == 2
        assert dict_loader.get_time_window("口腔护理") == 8
        assert dict_loader.get_time_window("输液") == 1

    def test_get_icon(self, dict_loader):
        """测试获取图标"""
        dict_loader.load_yaml()
        assert dict_loader.get_icon("翻身") == "🔄"
        assert dict_loader.get_icon("口腔护理") == "🪥"

    def test_default_dictionary(self, default_loader):
        """测试默认词典"""
        default_loader.load_yaml()
        assert default_loader.is_loaded() is True
        event_types = default_loader.get_all_event_types()
        assert "翻身" in event_types
        assert "口腔护理" in event_types

    def test_file_not_found(self):
        """测试文件不存在时使用默认词典"""
        loader = DictionaryLoader("nonexistent_path.yaml")
        result = loader.load_yaml()
        assert result is False
        assert loader.is_loaded() is True  # 应使用默认词典

    def test_get_all_keywords(self, dict_loader):
        """测试获取所有关键词"""
        dict_loader.load_yaml()
        keywords = dict_loader.get_all_keywords()
        assert isinstance(keywords, dict)
        assert "翻身" in keywords
        assert "输液" in keywords