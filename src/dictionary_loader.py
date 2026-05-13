"""
护理术语词典加载器
从 YAML 文件加载护理术语词典，支持按事件类型查询关键词列表
"""
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Set


class DictionaryLoader:
    """护理术语词典加载器"""

    def __init__(self, yaml_path: Optional[str] = None):
        """
        初始化词典加载器

        Args:
            yaml_path: YAML 词典文件路径，默认为 data/nursing_terms.yaml
        """
        self._yaml_path = yaml_path
        self._event_types: Dict[str, Dict] = {}
        self._keywords_index: Dict[str, Set[str]] = {}  # word -> event_types
        self._loaded = False

    def load_yaml(self, path: Optional[str] = None) -> bool:
        """
        从 YAML 文件加载词典

        Args:
            path: YAML 文件路径，若为 None 则使用初始化时的路径

        Returns:
            加载是否成功
        """
        load_path = path or self._yaml_path
        if not load_path:
            # 使用默认词典
            self._use_default_dictionary()
            return True

        try:
            with open(load_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)

            # 解析事件类型
            self._event_types = {}
            self._keywords_index = {}

            for event in data.get('event_types', []):
                name = event['name']
                self._event_types[name] = {
                    'name': name,
                    'category': event.get('category', ''),
                    'keywords': event.get('keywords', []),
                    'synonyms': event.get('synonyms', []),
                    'time_window': event.get('time_window', 4),
                    'icon': event.get('icon', '')
                }

                # 构建关键词索引
                for kw in event.get('keywords', []) + event.get('synonyms', []):
                    if kw not in self._keywords_index:
                        self._keywords_index[kw] = set()
                    self._keywords_index[kw].add(name)

            self._loaded = True
            return True

        except FileNotFoundError:
            print(f"警告：词典文件未找到: {load_path}，使用默认词典")
            self._use_default_dictionary()
            return False
        except yaml.YAMLError as e:
            print(f"警告：YAML 解析错误: {e}，使用默认词典")
            self._use_default_dictionary()
            return False

    def _use_default_dictionary(self) -> None:
        """使用默认词典（内置基本护理事件）"""
        self._event_types = {
            '翻身': {
                'name': '翻身',
                'category': '体位护理',
                'keywords': ['翻身', '2h翻身', 'Q2h', 'q2h', '协助翻身', '体位变换', '更换体位', '卧位'],
                'synonyms': ['左翻身', '右翻身', '侧卧', '俯卧'],
                'time_window': 2,
                'icon': '🔄'
            },
            '口腔护理': {
                'name': '口腔护理',
                'category': '基础护理',
                'keywords': ['口腔护理', '口腔清洁', '刷牙', '漱口', '会阴护理', '清洁口腔'],
                'synonyms': ['口腔冲洗', '口腔擦拭'],
                'time_window': 8,
                'icon': '🪥'
            },
            '疼痛评估': {
                'name': '疼痛评估',
                'category': '评估',
                'keywords': ['疼痛', '镇痛', 'NRS评分', '疼痛评分', 'VAS', '疼痛评估', '止痛'],
                'synonyms': ['镇痛处理', '止痛药', '疼痛程度'],
                'time_window': 4,
                'icon': '💉'
            },
            '输液': {
                'name': '输液',
                'category': '治疗',
                'keywords': ['输液', '点滴', '静脉输液', '注射', '点滴速度', '静滴', '微量泵', '输液泵'],
                'synonyms': ['静脉注射', '静注', '挂水'],
                'time_window': 1,
                'icon': '💧'
            },
            '吸氧': {
                'name': '吸氧',
                'category': '治疗',
                'keywords': ['吸氧', '氧气', '氧疗', '面罩吸氧', '鼻导管', '持续吸氧', '低流量吸氧'],
                'synonyms': ['氧饱和度', '给氧', '输氧'],
                'time_window': 2,
                'icon': '🌬️'
            }
        }

        # 构建默认关键词索引
        self._keywords_index = {}
        for name, event in self._event_types.items():
            for kw in event['keywords'] + event.get('synonyms', []):
                if kw not in self._keywords_index:
                    self._keywords_index[kw] = set()
                self._keywords_index[kw].add(name)

        self._loaded = True

    def is_loaded(self) -> bool:
        """检查词典是否已加载"""
        return self._loaded

    def get_event_keywords(self, event_type: str) -> List[str]:
        """
        获取指定事件类型的关键词列表

        Args:
            event_type: 事件类型名称

        Returns:
            关键词列表（含 keywords 和 synonyms）
        """
        if not self._loaded:
            self.load_yaml()

        event = self._event_types.get(event_type, {})
        return event.get('keywords', []) + event.get('synonyms', [])

    def get_all_event_types(self) -> List[str]:
        """
        获取所有事件类型名称列表

        Returns:
            事件类型名称列表
        """
        if not self._loaded:
            self.load_yaml()

        return list(self._event_types.keys())

    def get_event_info(self, event_type: str) -> Optional[Dict]:
        """
        获取指定事件类型的完整信息

        Args:
            event_type: 事件类型名称

        Returns:
            事件信息字典，若不存在则返回 None
        """
        if not self._loaded:
            self.load_yaml()

        return self._event_types.get(event_type)

    def is_match(self, word: str, event_type: str) -> bool:
        """
        检查单词是否匹配指定事件类型

        Args:
            word: 待检查的单词
            event_type: 事件类型名称

        Returns:
            是否匹配
        """
        if not self._loaded:
            self.load_yaml()

        return event_type in self._keywords_index.get(word, set())

    def find_matching_events(self, word: str) -> List[str]:
        """
        查找与单词匹配的所有事件类型

        Args:
            word: 待检查的单词

        Returns:
            匹配的事件类型名称列表
        """
        if not self._loaded:
            self.load_yaml()

        return list(self._keywords_index.get(word, set()))

    def get_time_window(self, event_type: str) -> float:
        """
        获取指定事件类型的时间窗口（小时）

        Args:
            event_type: 事件类型名称

        Returns:
            时间窗口（小时），默认 4 小时
        """
        if not self._loaded:
            self.load_yaml()

        event = self._event_types.get(event_type, {})
        return event.get('time_window', 4)

    def get_icon(self, event_type: str) -> str:
        """
        获取指定事件类型的图标

        Args:
            event_type: 事件类型名称

        Returns:
            emoji 图标
        """
        if not self._loaded:
            self.load_yaml()

        event = self._event_types.get(event_type, {})
        return event.get('icon', '📋')

    def get_all_keywords(self) -> Dict[str, Set[str]]:
        """
        获取所有关键词及其对应的事件类型

        Returns:
            {关键词: {事件类型集合}} 字典
        """
        if not self._loaded:
            self.load_yaml()

        return self._keywords_index.copy()