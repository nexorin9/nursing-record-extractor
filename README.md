# 护理记录事件结构化提取器

护理记录事件结构化提取器 - 输入护理记录自由文本，提取护理事件（翻身、口腔护理、疼痛评估、输液等）并生成结构化时间线。

## 功能特性

- **术语词典管理**：支持自定义护理事件类型及关键词
- **文本智能解析**：基于 jieba 分词和规则引擎提取护理事件
- **时间归一化**：将自然语言时间（昨晚、今晨等）转换为标准化时间戳
- **事件覆盖率计算**：计算指定时间段内护理行为的执行覆盖率
- **CLI 工具**：丰富的命令行界面，支持 extract/query/report 子命令
- **HTML 可视化**：支持时间线可视化和覆盖率报告导出

## 技术架构

```
护理记录自由文本
    ↓
文本预处理（分词、去停用词）
    ↓
护理术语词典 + 时间表达式提取
    ↓
护理事件提取规则引擎
    ↓
结构化事件列表 + 覆盖率报告
    ↓
HTML 可视化 / JSON 输出
```

## 安装使用

### 环境要求

- Python 3.8+

### 安装步骤

```bash
# 克隆项目
git clone <repository-url>
cd nursing-record-extractor

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

### 使用方法

#### 1. 提取护理事件

```bash
python -m src.cli extract -i data/sample_records.json -o output/events.json
```

#### 2. 查询覆盖率

```bash
python -m src.cli query --event 翻身 --start '2024-01-15 08:00' --end '2024-01-15 20:00'
```

#### 3. 生成报告

```bash
python -m src.cli report -i output/events.json --start '2024-01-15' --end '2024-01-15' -o output/report.html
```

## 项目结构

```
nursing-record-extractor/
├── src/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py              # CLI 主入口
│   ├── dictionary_loader.py # 术语词典加载器
│   ├── text_preprocessor.py # 文本预处理
│   ├── time_extractor.py    # 时间表达式提取
│   ├── event_extractor.py   # 护理事件提取
│   ├── coverage_calculator.py # 覆盖率计算
│   └── timeline_generator.py # 时间线生成
├── data/
│   ├── nursing_terms.yaml   # 护理术语词典
│   └── sample_records.json  # 示例数据
├── templates/
│   ├── timeline.html        # 时间线模板
│   └── coverage_report.html # 覆盖率报告模板
├── tests/
│   └── ...
├── requirements.txt
├── README.md
└── .gitignore
```

## 核心模块说明

### DictionaryLoader

加载和管理护理术语词典，支持按事件类型查询关键词。

### TextPreprocessor

对护理记录文本进行预处理：分词、去停用词、清洗特殊字符。

### TimeExtractor

从文本中提取时间表达式，支持绝对时间和相对时间归一化。

### NursingEventExtractor

核心规则引擎，提取护理事件并计算置信度。

### CoverageCalculator

计算护理行为覆盖率，输出统计报告。

### TimelineGenerator

生成可视化时间线数据，支持前端渲染。

## 输出格式

### 护理事件 JSON

```json
{
  "events": [
    {
      "event_type": "翻身",
      "timestamp": "2024-01-15T14:30:00",
      "raw_text": "14:30 协助患者翻身",
      "confidence": 0.95,
      "position": {"start": 0, "end": 10}
    }
  ],
  "metadata": {
    "record_id": "R001",
    "patient_id": "P001",
    "department": "ICU",
    "total_events": 15
  }
}
```

### 覆盖率报告

```json
{
  "coverage": [
    {
      "event_type": "翻身",
      "actual_count": 6,
      "expected_count": 6,
      "coverage_rate": 100.0,
      "status": "达标"
    }
  ],
  "time_range": {
    "start": "2024-01-15T08:00:00",
    "end": "2024-01-15T20:00:00"
  }
}
```

## 测试

```bash
pytest tests/ -v
```

## 许可

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
