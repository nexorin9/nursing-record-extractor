"""
护理记录文本预处理模块
对输入护理记录文本进行预处理：分词、去停用词、清洗特殊字符
"""
import re
from typing import List, Dict, Tuple
import jieba


class TextPreprocessor:
    """护理记录文本预处理器"""

    def __init__(self, stopwords: List[str] = None):
        """
        初始化预处理器

        Args:
            stopwords: 停用词列表，默认使用内置停用词
        """
        self._stopwords = stopwords or self._default_stopwords()
        self._initialized = False

    def _default_stopwords(self) -> List[str]:
        """内置停用词列表"""
        return [
            '的', '了', '是', '在', '有', '和', '与', '为', '对', '于',
            '上', '下', '中', '以', '及', '等', '因', '被', '将', '可',
            '或', '这', '那', '此', '我', '你', '他', '她', '它', '们',
            '来', '去', '到', '从', '着', '过', '把', '给', '让',
            '用', '做', '进行', '一个', '已', '经', '均', '为', '且'
        ]

    def initialize(self) -> None:
        """初始化分词器（添加领域特定词汇）"""
        if self._initialized:
            return

        # 添加护理领域特定词汇到分词器
        nursing_terms = [
            '翻身', '口腔护理', '疼痛评估', '输液', '吸氧', '导尿',
            '血糖监测', '生命体征', '俯卧位通气', '约束护理', '体温单',
            '血压', '脉搏', '呼吸', '心率', '血氧', 'NRS评分', 'VAS',
            '微量泵', '输液泵', '鼻导管', '面罩吸氧', '膀胱冲洗',
            '胰岛素', '皮下注射', '体位变换', '协助翻身', '保护性约束'
        ]
        for term in nursing_terms:
            jieba.add_word(term)

        self._initialized = True

    def clean_text(self, text: str) -> str:
        """
        清洗文本：去除多余空白、特殊字符、统一格式

        Args:
            text: 原始文本

        Returns:
            清洗后的文本
        """
        if not text:
            return ""

        # 替换多种空白字符为单个空格
        text = re.sub(r'[\s\u3000\xa0\u00a0]+', ' ', text)

        # 移除控制字符（换行、制表等）
        text = re.sub(r'[\n\r\t]', ' ', text)

        # 统一全角标点为半角
        text = self._normalize_punctuation(text)

        # 去除首尾空白
        text = text.strip()

        # 合并连续空格
        text = re.sub(r' +', ' ', text)

        return text

    def _normalize_punctuation(self, text: str) -> str:
        """统一标点符号（全角转半角）"""
        # 全角转半角映射
        punct_map = {
            '\u3002': '.',  # 。
            '\uff0c': ',',   # ，
            '\uff01': '!',  # ！
            '\uff1f': '?',  # ？
            '\uff1a': ':',  # ：
            '\uff1b': ';',  # ；
            '\u201c': '"',  # "
            '\u201d': '"',  # "
            '\u2018': "'",  # '
            '\u2019': "'",  # '
            '\uff08': '(',  # （
            '\uff09': ')',  # ）
            '\u3010': '[',  # 【
            '\u3011': ']',  # 】
            '\uff0d': '-',  # －
            '\u2014': '-'   # —
        }
        for full, half in punct_map.items():
            text = text.replace(full, half)
        return text

    def tokenize(self, text: str) -> List[str]:
        """
        对文本进行分词

        Args:
            text: 输入文本（应先调用 clean_text）

        Returns:
            分词结果列表
        """
        if not text:
            return []

        # 确保分词器已初始化
        if not self._initialized:
            self.initialize()

        # 使用 jieba 分词
        tokens = list(jieba.cut(text))

        # 过滤空白 token
        tokens = [t for t in tokens if t.strip() and t != ' ']

        return tokens

    def remove_stopwords(self, tokens: List[str]) -> List[str]:
        """
        去除停用词

        Args:
            tokens: 分词结果列表

        Returns:
            去除停用词后的列表
        """
        return [t for t in tokens if t.lower() not in self._stopwords]

    def preprocess(self, text: str) -> List[str]:
        """
        完整预处理流程：清洗 → 分词 → 去停用词

        Args:
            text: 原始文本

        Returns:
            处理后的词列表
        """
        # 清洗文本
        cleaned = self.clean_text(text)

        # 分词
        tokens = self.tokenize(cleaned)

        # 去停用词
        filtered = self.remove_stopwords(tokens)

        return filtered

    def batch_preprocess(self, texts: List[str]) -> List[List[str]]:
        """
        批量预处理多个文本

        Args:
            texts: 文本列表

        Returns:
            处理后的词列表（每个文本对应一个列表）
        """
        return [self.preprocess(text) for text in texts]

    def extract_keywords(self, text: str, top_k: int = 10) -> List[Tuple[str, int]]:
        """
        提取关键词（基于词频）

        Args:
            text: 输入文本
            top_k: 返回前 k 个关键词

        Returns:
            [(关键词, 词频), ...] 列表
        """
        tokens = self.preprocess(text)
        freq = {}
        for token in tokens:
            freq[token] = freq.get(token, 0) + 1

        # 按词频排序
        sorted_freq = sorted(freq.items(), key=lambda x: x[1], reverse=True)
        return sorted_freq[:top_k]

    def set_stopwords(self, stopwords: List[str]) -> None:
        """设置停用词列表"""
        self._stopwords = stopwords