"""
护理事件提取规则引擎
核心规则引擎：加载词典 → 分词 → 匹配关键词 → 确定事件类型 → 计算时间戳 → 输出结构化事件列表
"""
from dataclasses import dataclass
from typing import List, Optional, Dict, Tuple
from datetime import datetime

from .dictionary_loader import DictionaryLoader
from .text_preprocessor import TextPreprocessor
from .time_extractor import TimeExtractor, ExtractedTime


@dataclass
class NursingEvent:
    """护理事件数据结构"""
    event_type: str           # 事件类型（如：翻身、口腔护理）
    timestamp: Optional[datetime]  # 归一化后的时间戳
    raw_text: str            # 原始文本片段
    confidence: float         # 置信度 (0.0-1.0)
    position: int             # 在原文中的起始位置
    end_position: int         # 在原文中的结束位置
    matched_keywords: List[str]  # 匹配的关键词列表

    def to_dict(self) -> Dict:
        """转换为字典格式"""
        return {
            'event_type': self.event_type,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'raw_text': self.raw_text,
            'confidence': round(self.confidence, 2),
            'position': self.position,
            'end_position': self.end_position,
            'matched_keywords': self.matched_keywords
        }


class NursingEventExtractor:
    """护理事件提取器"""

    def __init__(
        self,
        dict_loader: Optional[DictionaryLoader] = None,
        time_extractor: Optional[TimeExtractor] = None,
        preprocessor: Optional[TextPreprocessor] = None
    ):
        """
        初始化事件提取器

        Args:
            dict_loader: 术语词典加载器（默认新建）
            time_extractor: 时间表达式提取器（默认新建）
            preprocessor: 文本预处理器（默认新建）
        """
        self._dict_loader = dict_loader or DictionaryLoader()
        self._time_extractor = time_extractor or TimeExtractor()
        self._preprocessor = preprocessor or TextPreprocessor()

        # 确保词典已加载
        if not self._dict_loader.is_loaded():
            self._dict_loader.load_yaml()

        # 确保预处理器已初始化
        self._preprocessor.initialize()

    def extract(self, text: str, base_time: Optional[datetime] = None) -> List[NursingEvent]:
        """
        从护理记录文本中提取护理事件

        Args:
            text: 输入护理记录文本
            base_time: 基准时间（用于归一化自然语言时间），默认当前时间

        Returns:
            护理事件列表
        """
        if not text or not text.strip():
            return []

        if base_time is None:
            base_time = datetime.now()

        # 1. 提取时间表达式
        extracted_times = self._time_extractor.extract(text, base_time)
        time_map = self._build_time_map(extracted_times)

        # 2. 预处理文本（分词）
        tokens = self._preprocessor.preprocess(text)

        # 3. 匹配关键词并提取事件
        events = self._match_events(text, tokens, time_map, base_time)

        # 4. 去重：相同类型+时间相近（within 5min）合并
        events = self._deduplicate_events(events)

        # 5. 按位置排序
        events.sort(key=lambda e: e.position)

        return events

    def _build_time_map(self, extracted_times: List[ExtractedTime]) -> Dict[int, datetime]:
        """
        构建位置到时间的映射

        Args:
            extracted_times: 提取的时间列表

        Returns:
            {位置: 时间戳} 字典
        """
        time_map = {}
        for et in extracted_times:
            if et.normalized:
                # 记录该时间表达式的中心位置
                center_pos = (et.start_pos + et.end_pos) // 2
                time_map[center_pos] = et.normalized
        return time_map

    def _match_events(
        self,
        text: str,
        tokens: List[str],
        time_map: Dict[int, datetime],
        base_time: datetime
    ) -> List[NursingEvent]:
        """
        匹配关键词提取事件

        Args:
            text: 原始文本
            tokens: 分词结果
            time_map: 位置-时间映射
            base_time: 基准时间

        Returns:
            护理事件列表
        """
        events = []
        all_keywords = self._dict_loader.get_all_keywords()

        # 在原始文本中搜索关键词匹配
        for keyword, event_types in all_keywords.items():
            # 使用原始文本搜索（保持上下文）
            pattern = keyword
            for match in self._find_all_matches(text, pattern):
                start_pos, end_pos = match

                # 确定该位置对应的时间
                event_time = self._get_time_at_position(start_pos, time_map, base_time)

                # 计算置信度
                confidence = self._calculate_confidence(keyword, event_types, text, start_pos, end_pos)

                # 为每个匹配的事件类型创建一个事件
                for event_type in event_types:
                    event = NursingEvent(
                        event_type=event_type,
                        timestamp=event_time,
                        raw_text=text[start_pos:end_pos],
                        confidence=confidence,
                        position=start_pos,
                        end_position=end_pos,
                        matched_keywords=[keyword]
                    )
                    events.append(event)

        return events

    def _find_all_matches(self, text: str, pattern: str) -> List[Tuple[int, int]]:
        """
        查找文本中所有匹配项的位置

        Args:
            text: 原始文本
            pattern: 搜索模式

        Returns:
            [(起始位置, 结束位置), ...] 列表
        """
        matches = []
        start = 0
        pattern_len = len(pattern)

        while True:
            pos = text.find(pattern, start)
            if pos == -1:
                break
            matches.append((pos, pos + pattern_len))
            start = pos + 1

        return matches

    def _get_time_at_position(
        self,
        position: int,
        time_map: Dict[int, datetime],
        default_time: datetime
    ) -> Optional[datetime]:
        """
        获取指定位置对应的时间

        Args:
            position: 文本位置
            time_map: 位置-时间映射
            default_time: 默认时间

        Returns:
            时间戳或 None
        """
        # 查找最近的时间点（前后 50 字符范围内）
        for pos, time in sorted(time_map.items()):
            if abs(pos - position) <= 50:
                return time
        return default_time

    def _calculate_confidence(
        self,
        keyword: str,
        event_types: set,
        text: str,
        start_pos: int,
        end_pos: int
    ) -> float:
        """
        计算事件置信度

        置信度因素：
        - 关键词匹配数
        - 上下文完整性
        - 关键词长度（越长越精确）
        - 是否为完整词匹配

        Args:
            keyword: 匹配的关键词
            event_types: 匹配的事件类型集合
            text: 原始文本
            start_pos: 匹配起始位置
            end_pos: 匹配结束位置

        Returns:
            置信度 (0.0-1.0)
        """
        base_confidence = 0.5

        # 关键词长度加成（长词更精确）
        length_bonus = min(len(keyword) / 10, 0.2)

        # 周围上下文加成
        context_bonus = 0.0
        if start_pos > 0 and end_pos < len(text):
            before = text[start_pos - 1]
            after = text[end_pos]
            # 前后是空白或标点，说明是完整匹配
            punct_chars = set('，。、；：""''""')
            if before.isspace() or before in punct_chars:
                if after.isspace() or after in punct_chars:
                    context_bonus = 0.15

        # 多关键词匹配加成（检查附近是否有其他相关关键词）
        nearby_bonus = 0.0
        context_window = text[max(0, start_pos - 20):min(len(text), end_pos + 20)]
        all_keywords = self._dict_loader.get_all_keywords()
        for kw in all_keywords:
            if kw != keyword and kw in context_window:
                nearby_bonus = 0.1
                break

        confidence = base_confidence + length_bonus + context_bonus + nearby_bonus
        return min(confidence, 1.0)

    def _deduplicate_events(self, events: List[NursingEvent]) -> List[NursingEvent]:
        """
        事件去重：相同类型+时间相近（within 5min）合并

        Args:
            events: 原始事件列表

        Returns:
            去重后的事件列表
        """
        if not events:
            return []

        # 按事件类型和位置分组
        groups: Dict[str, List[NursingEvent]] = {}
        for event in events:
            # 使用 (event_type, 位置区间) 作为键
            pos_key = event.position // 50 * 50  # 按50字符区间分组
            key = (event.event_type, pos_key)
            if key not in groups:
                groups[key] = []
            groups[key].append(event)

        # 合并每组事件
        result = []
        for key, group in groups.items():
            # 选择置信度最高的事件
            best = max(group, key=lambda e: e.confidence)
            # 合并匹配的关键词
            all_keywords = list(set(kw for e in group for kw in e.matched_keywords))
            best.matched_keywords = all_keywords
            # 如果有多个事件，取最大置信度
            best.confidence = max(e.confidence for e in group)
            result.append(best)

        return result

    def extract_single_event(self, text: str, event_type: str, base_time: Optional[datetime] = None) -> List[NursingEvent]:
        """
        提取指定类型的护理事件

        Args:
            text: 输入文本
            event_type: 事件类型名称
            base_time: 基准时间

        Returns:
            该类型的护理事件列表
        """
        all_events = self.extract(text, base_time)
        return [e for e in all_events if e.event_type == event_type]

    def get_supported_event_types(self) -> List[str]:
        """
        获取支持的事件类型列表

        Returns:
            事件类型名称列表
        """
        return self._dict_loader.get_all_event_types()

    def get_event_icon(self, event_type: str) -> str:
        """
        获取事件类型的图标

        Args:
            event_type: 事件类型名称

        Returns:
            emoji 图标
        """
        return self._dict_loader.get_icon(event_type)


def test():
    """简单测试函数"""
    extractor = NursingEventExtractor()

    test_texts = [
        "2024-01-15 14:30 给予输液治疗，30分钟前翻身一次",
        "昨晚翻身一次，今晨测量生命体征，疼痛评分6分",
        "患者于 2024/01/15 14:30 入院，给予口腔护理",
    ]

    for text in test_texts:
        print(f"\n文本: {text}")
        events = extractor.extract(text)
        for event in events:
            print(f"  [{event.event_type}] {event.raw_text} (置信度: {event.confidence:.2f})")


if __name__ == '__main__':
    test()