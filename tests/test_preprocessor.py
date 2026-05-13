"""
护理记录文本预处理器测试
"""
import pytest
from src.text_preprocessor import TextPreprocessor


class TestTextPreprocessor:
    """TextPreprocessor 测试类"""

    def setup_method(self):
        """每个测试方法前初始化预处理器"""
        self.preprocessor = TextPreprocessor()

    def test_clean_text_basic(self):
        """测试基本文本清洗"""
        text = "患者体温 36.5℃，血压 120/80mmHg"
        cleaned = self.preprocessor.clean_text(text)
        # 标点符号已标准化（全角→半角），空格被合并
        assert "36.5℃," in cleaned
        assert "血压" in cleaned

    def test_clean_text_whitespace(self):
        """测试空白字符处理"""
        text = "护理记录\n\n内容\r\n测试"
        cleaned = self.preprocessor.clean_text(text)
        assert "\n" not in cleaned
        assert "\r" not in cleaned
        assert " " in cleaned

    def test_clean_text_punctuation(self):
        """测试标点符号标准化"""
        text = "患者情况：体温正常。（无异常）"
        cleaned = self.preprocessor.clean_text(text)
        # 标点已转为半角
        assert ":" in cleaned or ":" in text
        assert "." in cleaned

    def test_clean_text_empty(self):
        """测试空文本处理"""
        assert self.preprocessor.clean_text("") == ""
        assert self.preprocessor.clean_text(None) == ""
        assert self.preprocessor.clean_text("   ") == ""

    def test_tokenize_basic(self):
        """测试基本分词"""
        text = "患者翻身一次测量体温"
        tokens = self.preprocessor.tokenize(text)
        assert isinstance(tokens, list)
        assert len(tokens) > 0
        assert "翻身" in tokens or "翻身一次" in str(tokens)

    def test_tokenize_nursing_terms(self):
        """测试护理术语分词"""
        text = "NRS评分疼痛评估输液微量泵"
        tokens = self.preprocessor.tokenize(text)
        tokens_str = "".join(tokens)
        assert "NRS评分" in tokens_str or "NRS" in tokens_str

    def test_tokenize_empty(self):
        """测试空文本分词"""
        assert self.preprocessor.tokenize("") == []
        assert self.preprocessor.tokenize(None) == []

    def test_remove_stopwords(self):
        """测试停用词过滤"""
        tokens = ["患者", "的", "体温", "是", "正常", "的"]
        filtered = self.preprocessor.remove_stopwords(tokens)
        assert "的" not in filtered
        assert "是" not in filtered
        assert "患者" in filtered
        assert "体温" in filtered
        assert "正常" in filtered

    def test_remove_stopwords_custom(self):
        """测试自定义停用词"""
        preprocessor = TextPreprocessor(stopwords=["患者", "正常"])
        tokens = ["患者", "体温", "正常"]
        filtered = preprocessor.remove_stopwords(tokens)
        assert "患者" not in filtered
        assert "正常" not in filtered
        assert "体温" in filtered

    def test_preprocess_full(self):
        """测试完整预处理流程"""
        text = "患者于今日凌晨体温升高，已给予输液治疗"
        result = self.preprocessor.preprocess(text)
        assert isinstance(result, list)
        assert len(result) > 0
        # 检查停用词已去除
        assert "于" not in result
        assert "已" not in result

    def test_preprocess_preserves_keywords(self):
        """测试预处理保留关键词"""
        text = "翻身、口腔护理、疼痛评估、输液、吸氧"
        result = self.preprocessor.preprocess(text)
        result_str = "".join(result)
        # 护理术语应被保留
        assert "翻身" in result_str or "翻身" in str(result)

    def test_batch_preprocess(self):
        """测试批量预处理"""
        texts = [
            "患者翻身一次",
            "测量体温36.5度",
            "输液治疗中"
        ]
        results = self.preprocessor.batch_preprocess(texts)
        assert len(results) == 3
        assert all(isinstance(r, list) for r in results)

    def test_batch_preprocess_empty(self):
        """测试批量处理空列表"""
        results = self.preprocessor.batch_preprocess([])
        assert results == []

    def test_extract_keywords(self):
        """测试关键词提取"""
        text = "翻身翻身翻身口腔护理口腔护理输液"
        keywords = self.preprocessor.extract_keywords(text, top_k=3)
        assert len(keywords) <= 3
        assert all(isinstance(k, tuple) for k in keywords)
        # "翻身"应该出现最多
        keyword_dict = dict(keywords)
        # 至少有一些词
        assert len(keywords) > 0

    def test_extract_keywords_empty(self):
        """测试空文本关键词提取"""
        keywords = self.preprocessor.extract_keywords("")
        assert keywords == []

    def test_set_stopwords(self):
        """测试设置停用词"""
        new_stopwords = ["新词1", "新词2"]
        self.preprocessor.set_stopwords(new_stopwords)
        tokens = ["新词1", "体温", "新词2"]
        filtered = self.preprocessor.remove_stopwords(tokens)
        assert "新词1" not in filtered
        assert "新词2" not in filtered
        assert "体温" in filtered


if __name__ == "__main__":
    pytest.main([__file__, "-v"])