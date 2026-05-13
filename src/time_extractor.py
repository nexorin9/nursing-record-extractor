"""
护理记录时间表达式提取模块
从护理记录文本中提取时间表达式（绝对时间、相对时间、自然语言时间）并转换为标准化时间戳
"""
import re
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass


@dataclass
class ExtractedTime:
    """提取的时间表达式"""
    raw: str           # 原始文本
    normalized: Optional[datetime]  # 归一化后的时间戳
    start_pos: int     # 在原文中的起始位置
    end_pos: int       # 在原文中的结束位置
    time_type: str     # 时间类型：absolute, relative, natural


class TimeExtractor:
    """护理记录时间表达式提取器"""

    # 绝对时间正则模式
    ABSOLUTE_PATTERNS = [
        # 2024-01-15 14:30
        (r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?\s+\d{1,2}:\d{2}(?::\d{2})?)', 'datetime'),
        # 2024/01/15 14:30
        (r'(\d{4}/\d{1,2}/\d{1,2}\s+\d{1,2}:\d{2})', 'datetime'),
        # 14:30
        (r'(\d{1,2}:\d{2})', 'time'),
        # 2024-01-15
        (r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)', 'date'),
        # 01-15
        (r'(\d{1,2}[-/月]\d{1,2}[日]?)', 'month_day'),
    ]

    # 自然语言时间词
    NATURAL_TIME_WORDS = {
        '刚才': timedelta(minutes=5),
        '稍早': timedelta(minutes=10),
        '早些时候': timedelta(minutes=30),
        '不久': timedelta(minutes=10),
        '不久之前': timedelta(minutes=15),
        '昨晚': timedelta(days=1),
        '今晨': timedelta(hours=0),
        '今早': timedelta(hours=0),
        '今晨': timedelta(hours=0),
        '昨天下午': timedelta(hours=0),
        '今天上午': timedelta(hours=0),
        '今天下午': timedelta(hours=12),
        '今天': timedelta(hours=0),
        '昨天': timedelta(days=1),
        '前天': timedelta(days=2),
        '明天': timedelta(days=-1),
        '大前天': timedelta(days=3),
    }

    # 相对时间正则模式
    RELATIVE_PATTERNS = [
        (r'(\d+(?:\.\d+)?)\s*(?:小时|时|h|hr)\s*(?:前| ago)', 'hours_ago'),
        (r'(\d+)\s*(?:分钟|分|min|m)\s*(?:前| ago)', 'minutes_ago'),
        (r'(\d+)\s*(?:秒前|秒 ago)', 'seconds_ago'),
        (r'(\d+)\s*(?:天前|日前|前天)', 'days_ago'),
        (r'(\d+)\s*(?:分钟后|之后| later)', 'minutes_later'),
        (r'(\d+)\s*(?:小时后|之后| later)', 'hours_later'),
        (r'约?\s*(\d+)\s*(?:小时|时)', 'hours'),
        (r'半\s*(?:小时|时)', 'half_hour'),
        (r'半小时', 'half_hour'),
    ]

    def __init__(self):
        """初始化时间提取器"""
        self._compiled_patterns = self._compile_patterns()

    def _compile_patterns(self) -> List[Tuple[re.Pattern, str]]:
        """编译所有正则模式"""
        patterns = []
        for pattern, ptype in self.ABSOLUTE_PATTERNS:
            patterns.append((re.compile(pattern), ptype))
        for pattern, ptype in self.RELATIVE_PATTERNS:
            patterns.append((re.compile(pattern), ptype))
        return patterns

    def extract_absolute(self, text: str) -> List[ExtractedTime]:
        """
        提取绝对时间表达式

        Args:
            text: 输入文本

        Returns:
            提取的时间列表
        """
        results = []
        for pattern, ptype in self.ABSOLUTE_PATTERNS:
            compiled = re.compile(pattern)
            for match in compiled.finditer(text):
                normalized = self._normalize_absolute(match.group(), ptype)
                results.append(ExtractedTime(
                    raw=match.group(),
                    normalized=normalized,
                    start_pos=match.start(),
                    end_pos=match.end(),
                    time_type='absolute'
                ))
        return results

    def extract_relative(self, text: str) -> List[ExtractedTime]:
        """
        提取相对时间表达式

        Args:
            text: 输入文本

        Returns:
            提取的时间列表
        """
        results = []
        for pattern, ptype in self.RELATIVE_PATTERNS:
            for match in re.finditer(pattern, text):
                normalized = self._normalize_relative(match.group(), ptype)
                results.append(ExtractedTime(
                    raw=match.group(),
                    normalized=normalized,
                    start_pos=match.start(),
                    end_pos=match.end(),
                    time_type='relative'
                ))
        return results

    def extract_natural(self, text: str) -> List[ExtractedTime]:
        """
        提取自然语言时间表达式

        Args:
            text: 输入文本

        Returns:
            提取的时间列表
        """
        results = []
        # 按长度降序排列关键词，避免短词干扰
        sorted_words = sorted(self.NATURAL_TIME_WORDS.keys(), key=len, reverse=True)
        for word in sorted_words:
            pattern = re.compile(re.escape(word))
            for match in pattern.finditer(text):
                results.append(ExtractedTime(
                    raw=match.group(),
                    normalized=None,  # 自然语言时间需要基准时间才能归一化
                    start_pos=match.start(),
                    end_pos=match.end(),
                    time_type='natural'
                ))
        return results

    def _normalize_absolute(self, raw: str, ptype: str) -> Optional[datetime]:
        """
        归一化绝对时间

        Args:
            raw: 原始时间文本
            ptype: 时间类型

        Returns:
            归一化的 datetime 对象
        """
        try:
            if ptype == 'datetime':
                # 替换分隔符
                normalized = re.sub(r'[-/年]', '-', raw)
                normalized = re.sub(r'[-/月]', '-', normalized)
                normalized = re.sub(r'[日]', '', normalized)
                # 尝试带秒的格式，再尝试不带秒的格式
                try:
                    return datetime.strptime(normalized.strip(), '%Y-%m-%d %H:%M:%S')
                except ValueError:
                    return datetime.strptime(normalized.strip(), '%Y-%m-%d %H:%M')
            elif ptype == 'time':
                # 仅时间，需结合日期，返回time对象
                return datetime.strptime(raw, '%H:%M:%S')
            elif ptype == 'date':
                normalized = re.sub(r'[-/年]', '-', raw)
                normalized = re.sub(r'[-/月]', '-', normalized)
                normalized = re.sub(r'[日]', '', normalized)
                return datetime.strptime(normalized.strip(), '%Y-%m-%d')
            elif ptype == 'month_day':
                # 月-日格式，使用今年
                parts = re.split(r'[-/月]', raw)
                month = int(parts[0])
                day = int(re.sub(r'[日]', '', parts[1]))
                now = datetime.now()
                return datetime(now.year, month, day)
        except (ValueError, IndexError):
            pass
        return None

    def _normalize_relative(self, raw: str, ptype: str) -> Optional[datetime]:
        """
        归一化相对时间（返回相对于当前时间的偏移）

        Args:
            raw: 原始时间文本
            ptype: 时间类型

        Returns:
            datetime 对象（已应用偏移）
        """
        now = datetime.now()
        try:
            if ptype == 'hours_ago':
                match = re.search(r'(\d+(?:\.\d+)?)', raw)
                if match:
                    hours = float(match.group(1))
                    return now - timedelta(hours=hours)
            elif ptype == 'minutes_ago':
                match = re.search(r'(\d+)', raw)
                if match:
                    minutes = int(match.group(1))
                    return now - timedelta(minutes=minutes)
            elif ptype == 'seconds_ago':
                match = re.search(r'(\d+)', raw)
                if match:
                    seconds = int(match.group(1))
                    return now - timedelta(seconds=seconds)
            elif ptype == 'days_ago':
                match = re.search(r'(\d+)', raw)
                if match:
                    days = int(match.group(1))
                    return now - timedelta(days=days)
            elif ptype == 'minutes_later':
                match = re.search(r'(\d+)', raw)
                if match:
                    minutes = int(match.group(1))
                    return now + timedelta(minutes=minutes)
            elif ptype == 'hours_later':
                match = re.search(r'(\d+)', raw)
                if match:
                    hours = int(match.group(1))
                    return now + timedelta(hours=hours)
            elif ptype == 'half_hour':
                return now - timedelta(minutes=30)
        except (ValueError, AttributeError):
            pass
        return None

    def extract(self, text: str, base_time: Optional[datetime] = None) -> List[ExtractedTime]:
        """
        提取所有类型的时间表达式

        Args:
            text: 输入文本
            base_time: 基准时间（用于归一化自然语言时间），默认为当前时间

        Returns:
            提取的时间列表
        """
        if not text:
            return []

        results = []

        # 提取各类时间表达式
        results.extend(self.extract_absolute(text))
        results.extend(self.extract_relative(text))
        results.extend(self.extract_natural(text))

        # 对自然语言时间进行归一化
        if base_time is None:
            base_time = datetime.now()

        for result in results:
            if result.time_type == 'natural' and result.normalized is None:
                result.normalized = self._normalize_natural(result.raw, base_time)

        # 按起始位置排序
        results.sort(key=lambda x: x.start_pos)

        return results

    def _normalize_natural(self, raw: str, base_time: datetime) -> Optional[datetime]:
        """
        归一化自然语言时间

        Args:
            raw: 原始文本
            base_time: 基准时间

        Returns:
            归一化后的 datetime
        """
        delta = self.NATURAL_TIME_WORDS.get(raw)
        if delta is not None:
            return base_time - delta
        return None

    def normalize_to_timestamp(self, time_str: str, base_time: Optional[datetime] = None) -> Optional[datetime]:
        """
        将时间字符串归一化为时间戳

        Args:
            time_str: 时间字符串
            base_time: 基准时间（默认当前时间）

        Returns:
            归一化后的 datetime，若无法解析则返回 None
        """
        if base_time is None:
            base_time = datetime.now()

        # 尝试自然语言时间
        if time_str in self.NATURAL_TIME_WORDS:
            return base_time - self.NATURAL_TIME_WORDS[time_str]

        # 尝试绝对时间
        for pattern, ptype in self.ABSOLUTE_PATTERNS:
            match = re.search(pattern, time_str)
            if match:
                return self._normalize_absolute(match.group(), ptype)

        # 尝试相对时间
        for pattern, ptype in self.RELATIVE_PATTERNS:
            match = re.search(pattern, time_str)
            if match:
                return self._normalize_relative(match.group(), ptype)

        return None


def test():
    """简单测试函数"""
    extractor = TimeExtractor()

    test_texts = [
        "2024-01-15 14:30 给予输液治疗",
        "昨晚翻身一次，今晨测量生命体征",
        "30分钟前给予止痛药",
        "患者于 2024/01/15 14:30 入院",
        "2小时前出现疼痛，NRS评分6分",
    ]

    for text in test_texts:
        print(f"\n文本: {text}")
        times = extractor.extract(text)
        for t in times:
            print(f"  [{t.time_type}] {t.raw} -> {t.normalized}")