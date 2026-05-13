# Nursing Record Event Structured Extractor

Extracts nursing events (turning, oral care, pain assessment, infusion, etc.) from free-text nursing records and generates structured timelines.

## Features

- **Term Dictionary Management**: Supports custom nursing event types and keywords
- **Intelligent Text Parsing**: Extracts nursing events using jieba word segmentation and rule engine
- **Time Normalization**: Converts natural language time expressions (e.g., "last night", "this morning") into standardized timestamps
- **Event Coverage Calculation**: Calculates execution coverage rate of nursing behaviors within a specified time period
- **CLI Tool**: Rich command-line interface with extract/query/report subcommands
- **HTML Visualization**: Supports timeline visualization and coverage report export

## Technical Architecture

```
Nursing Record Free Text
    ↓
Text Preprocessing (word segmentation, stop word removal)
    ↓
Nursing Term Dictionary + Time Expression Extraction
    ↓
Nursing Event Extraction Rule Engine
    ↓
Structured Event List + Coverage Report
    ↓
HTML Visualization / JSON Output
```

## Installation

### Environment Requirements

- Python 3.8+

### Installation Steps

```bash
# Clone the project
git clone <repository-url>
cd nursing-record-extractor

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt
```

### Usage

#### 1. Extract Nursing Events

```bash
python -m src.cli extract -i data/sample_records.json -o output/events.json
```

#### 2. Query Coverage

```bash
python -m src.cli query --event 翻身 --start '2024-01-15 08:00' --end '2024-01-15 20:00'
```

#### 3. Generate Report

```bash
python -m src.cli report -i output/events.json --start '2024-01-15' --end '2024-01-15' -o output/report.html
```

## Project Structure

```
nursing-record-extractor/
├── src/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py              # CLI main entry
│   ├── dictionary_loader.py # Term dictionary loader
│   ├── text_preprocessor.py # Text preprocessing
│   ├── time_extractor.py    # Time expression extraction
│   ├── event_extractor.py   # Nursing event extraction
│   ├── coverage_calculator.py # Coverage calculation
│   └── timeline_generator.py # Timeline generation
├── data/
│   ├── nursing_terms.yaml   # Nursing term dictionary
│   └── sample_records.json  # Sample data
├── templates/
│   ├── timeline.html        # Timeline template
│   └── coverage_report.html # Coverage report template
├── tests/
│   └── ...
├── requirements.txt
├── README.md
└── .gitignore
```

## Core Module Description

### DictionaryLoader

Loads and manages nursing term dictionary, supports keyword lookup by event type.

### TextPreprocessor

Preprocesses nursing record text: word segmentation, stop word removal, special character cleaning.

### TimeExtractor

Extracts time expressions from text, supports absolute and relative time normalization.

### NursingEventExtractor

Core rule engine that extracts nursing events and calculates confidence scores.

### CoverageCalculator

Calculates nursing behavior coverage and outputs statistical reports.

### TimelineGenerator

Generates visualization timeline data for frontend rendering.

## Output Format

### Nursing Event JSON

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

### Coverage Report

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

## Testing

```bash
pytest tests/ -v
```

## License

MIT License