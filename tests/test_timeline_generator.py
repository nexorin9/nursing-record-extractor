"""
测试护理事件时间线生成器
"""
import pytest
from datetime import datetime, timedelta

from src.timeline_generator import (
    TimelineGenerator, TimelineNode, TimelineEdge,
    TimelineMetadata, TimelineData
)
from src.event_extractor import NursingEvent


class TestTimelineGenerator:
    """TimelineGenerator 测试类"""

    def setup_method(self):
        """每个测试方法前初始化"""
        self.generator = TimelineGenerator()

    def _create_event(
        self,
        event_type: str,
        hours_ago: float,
        raw_text: str = '测试文本'
    ) -> NursingEvent:
        """创建测试事件"""
        return NursingEvent(
            event_type=event_type,
            timestamp=datetime.now() - timedelta(hours=hours_ago),
            raw_text=raw_text,
            confidence=0.9,
            position=0,
            end_position=10,
            matched_keywords=[event_type]
        )

    def test_generate_empty_events(self):
        """测试空事件列表"""
        timeline = self.generator.generate([])
        assert timeline.nodes == []
        assert timeline.edges == []
        assert timeline.metadata is None

    def test_generate_single_event(self):
        """测试单个事件"""
        event = self._create_event('翻身', 2)
        timeline = self.generator.generate([event], patient_id='P001')

        assert len(timeline.nodes) == 1
        assert len(timeline.edges) == 0
        assert timeline.metadata.event_count == 1
        assert timeline.metadata.patient_id == 'P001'

    def test_generate_multiple_events_sorted(self):
        """测试多事件按时间排序（升序：最早的事件在前）"""
        events = [
            self._create_event('输液', 5),
            self._create_event('翻身', 3),
            self._create_event('疼痛评估', 1),
        ]
        timeline = self.generator.generate(events, patient_id='P002')

        # 检查节点顺序（应按时间升序排列，最早的事件在前）
        assert len(timeline.nodes) == 3
        assert timeline.nodes[0].event_type == '输液'  # 5小时前，最早
        assert timeline.nodes[1].event_type == '翻身'  # 3小时前
        assert timeline.nodes[2].event_type == '疼痛评估'  # 1小时前，最近

    def test_generate_edges(self):
        """测试边的生成"""
        events = [
            self._create_event('翻身', 5),
            self._create_event('输液', 3),
            self._create_event('体温测量', 1),
        ]
        timeline = self.generator.generate(events)

        assert len(timeline.edges) == 2
        # 第一条边：从翻身到输液
        assert timeline.edges[0].from_id == 'event_1'
        assert timeline.edges[0].to_id == 'event_2'
        assert timeline.edges[0].duration_seconds == 2 * 3600  # 2小时

        # 第二条边：从输液到体温
        assert timeline.edges[1].from_id == 'event_2'
        assert timeline.edges[1].to_id == 'event_3'
        assert timeline.edges[1].duration_seconds == 2 * 3600  # 2小时

    def test_metadata_event_type_summary(self):
        """测试元数据中的事件类型统计"""
        events = [
            self._create_event('翻身', 5),
            self._create_event('输液', 4),
            self._create_event('翻身', 3),
            self._create_event('体温测量', 2),
            self._create_event('翻身', 1),
        ]
        timeline = self.generator.generate(events)

        assert timeline.metadata.event_type_summary['翻身'] == 3
        assert timeline.metadata.event_type_summary['输液'] == 1
        assert timeline.metadata.event_type_summary['体温测量'] == 1

    def test_metadata_total_hours(self):
        """测试总时长计算"""
        events = [
            self._create_event('翻身', 5),
            self._create_event('疼痛评估', 1),
        ]
        timeline = self.generator.generate(events)

        assert 3.9 < timeline.metadata.total_hours < 4.1  # 约4小时

    def test_custom_icon_config(self):
        """测试自定义图标配置"""
        custom_icons = {
            '翻身': '🔃',
            '输液': '💉'
        }
        generator = TimelineGenerator(icon_config=custom_icons)
        events = [self._create_event('翻身', 2)]

        timeline = generator.generate(events)
        assert timeline.nodes[0].icon == '🔃'

    def test_default_icons(self):
        """测试默认图标映射"""
        icon_tests = [
            ('翻身', '🔄'),
            ('口腔护理', '🪥'),
            ('疼痛评估', '💉'),
            ('输液', '💧'),
            ('吸氧', '🌬️'),
        ]

        for event_type, expected_icon in icon_tests:
            events = [self._create_event(event_type, 2)]
            timeline = self.generator.generate(events)
            assert timeline.nodes[0].icon == expected_icon, f"{event_type} should be {expected_icon}"

    def test_unknown_event_type_icon(self):
        """测试未知事件类型使用默认图标"""
        events = [self._create_event('未知类型', 2)]
        timeline = self.generator.generate(events)
        assert timeline.nodes[0].icon == '📋'

    def test_format_duration(self):
        """测试时间间隔格式化"""
        # 0秒
        assert self.generator._format_duration(0) == "0分钟"

        # 30分钟
        assert self.generator._format_duration(30 * 60) == "30分钟"

        # 1小时30分钟
        result = self.generator._format_duration(1.5 * 3600)
        assert "1小时" in result and "30分钟" in result

        # 2小时（不含0分钟）
        assert self.generator._format_duration(2 * 3600) == "2小时"

        # 超过1天
        result = self.generator._format_duration(25 * 3600)
        assert "25小时" in result

    def test_to_dict(self):
        """测试转换为字典格式"""
        events = [
            self._create_event('翻身', 3),
            self._create_event('输液', 1),
        ]
        timeline = self.generator.generate(events, patient_id='P001')
        data = timeline.to_dict()

        assert 'nodes' in data
        assert 'edges' in data
        assert 'metadata' in data
        assert len(data['nodes']) == 2
        assert len(data['edges']) == 1

    def test_generate_json(self):
        """测试 JSON 输出"""
        events = [
            self._create_event('翻身', 3),
        ]
        json_str = self.generator.generate_json(events, patient_id='P001')
        assert '"patient_id": "P001"' in json_str
        assert '"event_count": 1' in json_str

    def test_generate_json_with_indent(self):
        """测试带缩进的 JSON 输出"""
        events = [self._create_event('翻身', 3)]
        json_str = self.generator.generate_json(events, indent=2)
        assert '\n' in json_str  # 有换行

    def test_node_to_dict(self):
        """测试节点转换为字典"""
        node = TimelineNode(
            id='event_1',
            event_type='翻身',
            timestamp=datetime.now(),
            raw_text='翻身一次',
            confidence=0.9,
            icon='🔄'
        )
        data = node.to_dict()

        assert data['id'] == 'event_1'
        assert data['event_type'] == '翻身'
        assert 'timestamp' in data
        assert data['raw_text'] == '翻身一次'
        assert data['confidence'] == 0.9
        assert data['icon'] == '🔄'

    def test_edge_to_dict(self):
        """测试边转换为字典"""
        edge = TimelineEdge(
            from_id='event_1',
            to_id='event_2',
            duration_seconds=3600,
            duration_text='1小时0分钟'
        )
        data = edge.to_dict()

        assert data['from'] == 'event_1'
        assert data['to'] == 'event_2'
        assert data['duration_seconds'] == 3600
        assert data['duration_text'] == '1小时0分钟'

    def test_metadata_to_dict(self):
        """测试元数据转换为字典"""
        metadata = TimelineMetadata(
            patient_id='P001',
            start_time=datetime.now() - timedelta(hours=5),
            end_time=datetime.now(),
            total_hours=5.0,
            event_count=3,
            event_type_summary={'翻身': 2, '输液': 1}
        )
        data = metadata.to_dict()

        assert data['patient_id'] == 'P001'
        assert 'start_time' in data
        assert 'end_time' in data
        assert data['total_hours'] == 5.0
        assert data['event_count'] == 3
        assert data['event_type_summary']['翻身'] == 2