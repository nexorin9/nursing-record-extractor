"""
护理事件时间线生成器
将提取的护理事件列表转换为可视化时间线数据
"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime

from .event_extractor import NursingEvent


@dataclass
class TimelineNode:
    """时间线节点"""
    id: str
    event_type: str
    timestamp: Optional[datetime]
    raw_text: str
    confidence: float
    icon: str

    def to_dict(self) -> Dict:
        """转换为字典格式"""
        return {
            'id': self.id,
            'event_type': self.event_type,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'raw_text': self.raw_text,
            'confidence': round(self.confidence, 2),
            'icon': self.icon
        }


@dataclass
class TimelineEdge:
    """时间线边（连接相邻事件）"""
    from_id: str
    to_id: str
    duration_seconds: int  # 间隔秒数
    duration_text: str    # 人类可读文本

    def to_dict(self) -> Dict:
        """转换为字典格式"""
        return {
            'from': self.from_id,
            'to': self.to_id,
            'duration_seconds': self.duration_seconds,
            'duration_text': self.duration_text
        }


@dataclass
class TimelineMetadata:
    """时间线元数据"""
    patient_id: str
    start_time: Optional[datetime]
    end_time: Optional[datetime]
    total_hours: float
    event_count: int
    event_type_summary: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """转换为字典格式"""
        return {
            'patient_id': self.patient_id,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'total_hours': round(self.total_hours, 2),
            'event_count': self.event_count,
            'event_type_summary': self.event_type_summary
        }


@dataclass
class TimelineData:
    """完整的时间线数据"""
    nodes: List[TimelineNode] = field(default_factory=list)
    edges: List[TimelineEdge] = field(default_factory=list)
    metadata: Optional[TimelineMetadata] = None

    def to_dict(self) -> Dict:
        """转换为字典格式"""
        return {
            'nodes': [n.to_dict() for n in self.nodes],
            'edges': [e.to_dict() for e in self.edges],
            'metadata': self.metadata.to_dict() if self.metadata else None
        }


class TimelineGenerator:
    """护理事件时间线生成器"""

    # 事件类型图标映射
    DEFAULT_ICONS = {
        '翻身': '🔄',
        '口腔护理': '🪥',
        '疼痛评估': '💉',
        '输液': '💧',
        '吸氧': '🌬️',
        '导尿': '🚰',
        '血糖监测': '🩸',
        '生命体征': '📊',
        '俯卧位通气': '🫁',
        '约束护理': '⛓️'
    }

    def __init__(self, icon_config: Optional[Dict[str, str]] = None):
        """
        初始化时间线生成器

        Args:
            icon_config: 事件类型 -> 图标 的自定义映射
        """
        self._icon_config = icon_config or {}

    def generate(
        self,
        events: List[NursingEvent],
        patient_id: str = 'unknown',
        time_range: Optional[tuple] = None
    ) -> TimelineData:
        """
        从护理事件列表生成时间线数据

        Args:
            events: 护理事件列表
            patient_id: 患者ID
            time_range: 时间范围 (start_time, end_time)，若为 None 则从事件中推断

        Returns:
            TimelineData 对象
        """
        if not events:
            return TimelineData()

        # 按时间排序（升序： oldest first for timeline visualization）
        sorted_events = sorted(events, key=lambda e: e.timestamp or datetime.min)

        # 生成节点
        nodes = []
        event_type_counts: Dict[str, int] = {}

        for i, event in enumerate(sorted_events):
            node_id = f"event_{i + 1}"

            # 获取图标
            icon = self._get_icon(event.event_type)

            # 统计事件类型
            event_type_counts[event.event_type] = event_type_counts.get(event.event_type, 0) + 1

            node = TimelineNode(
                id=node_id,
                event_type=event.event_type,
                timestamp=event.timestamp,
                raw_text=event.raw_text,
                confidence=event.confidence,
                icon=icon
            )
            nodes.append(node)

        # 生成边（相邻事件之间的连接）
        edges = []
        for i in range(len(sorted_events) - 1):
            current_event = sorted_events[i]
            next_event = sorted_events[i + 1]

            if current_event.timestamp and next_event.timestamp:
                delta = next_event.timestamp - current_event.timestamp
                duration_seconds = int(delta.total_seconds())
                duration_text = self._format_duration(duration_seconds)

                edge = TimelineEdge(
                    from_id=f"event_{i + 1}",
                    to_id=f"event_{i + 2}",
                    duration_seconds=duration_seconds,
                    duration_text=duration_text
                )
                edges.append(edge)

        # 生成元数据
        timestamps = [e.timestamp for e in sorted_events if e.timestamp]
        start_time = min(timestamps) if timestamps else None
        end_time = max(timestamps) if timestamps else None

        total_hours = 0.0
        if start_time and end_time:
            total_hours = (end_time - start_time).total_seconds() / 3600

        metadata = TimelineMetadata(
            patient_id=patient_id,
            start_time=start_time,
            end_time=end_time,
            total_hours=total_hours,
            event_count=len(events),
            event_type_summary=event_type_counts
        )

        return TimelineData(nodes=nodes, edges=edges, metadata=metadata)

    def _get_icon(self, event_type: str) -> str:
        """获取事件类型的图标"""
        if event_type in self._icon_config:
            return self._icon_config[event_type]
        return self.DEFAULT_ICONS.get(event_type, '📋')

    def _format_duration(self, seconds: int) -> str:
        """
        格式化时间间隔为人类可读文本

        Args:
            seconds: 秒数

        Returns:
            人类可读文本，如 "2小时30分钟"
        """
        if seconds < 0:
            seconds = -seconds

        if seconds == 0:
            return "0分钟"

        hours = seconds // 3600
        minutes = (seconds % 3600) // 60

        parts = []
        if hours > 0:
            parts.append(f"{int(hours)}小时")
        if minutes > 0:
            parts.append(f"{int(minutes)}分钟")

        return "".join(parts)

    def generate_json(
        self,
        events: List[NursingEvent],
        patient_id: str = 'unknown',
        time_range: Optional[tuple] = None,
        indent: Optional[int] = None
    ) -> str:
        """
        生成时间线 JSON 字符串

        Args:
            events: 护理事件列表
            patient_id: 患者ID
            time_range: 时间范围
            indent: JSON 缩进（None 表示不缩进）

        Returns:
            JSON 字符串
        """
        import json
        timeline = self.generate(events, patient_id, time_range)
        return json.dumps(timeline.to_dict(), ensure_ascii=False, indent=indent)


def test():
    """简单测试函数"""
    from datetime import datetime, timedelta

    generator = TimelineGenerator()

    # 创建测试事件
    now = datetime.now()
    events = [
        NursingEvent('翻身', now - timedelta(hours=6), '协助翻身', 0.9, 10, 20, ['翻身']),
        NursingEvent('输液', now - timedelta(hours=5, minutes=30), '输液治疗开始', 0.85, 50, 70, ['输液']),
        NursingEvent('体温测量', now - timedelta(hours=4), '测量体温36.8', 0.9, 100, 120, ['体温']),
        NursingEvent('疼痛评估', now - timedelta(hours=2), '疼痛评分4分', 0.85, 150, 170, ['疼痛']),
        NursingEvent('翻身', now - timedelta(hours=1), '再次翻身', 0.9, 200, 215, ['翻身']),
    ]

    timeline = generator.generate(events, patient_id='P001')

    print(f"患者: {timeline.metadata.patient_id}")
    print(f"时间范围: {timeline.metadata.start_time} - {timeline.metadata.end_time}")
    print(f"总时长: {timeline.metadata.total_hours:.2f} 小时")
    print(f"事件数: {timeline.metadata.event_count}")
    print(f"\n事件类型统计: {timeline.metadata.event_type_summary}")
    print(f"\n节点数: {len(timeline.nodes)}")
    print(f"边数: {len(timeline.edges)}")

    print("\n--- 时间线 JSON ---")
    print(generator.generate_json(events, patient_id='P001', indent=2))


if __name__ == '__main__':
    test()