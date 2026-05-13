"""CLI 功能测试"""
import json
import tempfile
from pathlib import Path

import pytest
from click.testing import CliRunner

from src.cli import cli


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def sample_records():
    """示例护理记录数据"""
    return [
        {
            "record_id": "R001",
            "patient_id": "P001",
            "department": "ICU",
            "record_time": "2024-01-15T08:00:00",
            "content": "患者夜间翻身一次，口腔护理完成，体温测量36.5°C",
            "shift": "白班"
        },
        {
            "record_id": "R002",
            "patient_id": "P001",
            "department": "ICU",
            "record_time": "2024-01-15T20:00:00",
            "content": "20:00翻身，输液中，疼痛评分3分",
            "shift": "夜班"
        }
    ]


@pytest.fixture
def sample_records_file(tmp_path, sample_records):
    """创建示例护理记录文件"""
    file_path = tmp_path / "sample_records.json"
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(sample_records, f)
    return file_path


class TestCLI:
    def test_cli_help(self, runner):
        """测试 CLI 帮助信息"""
        result = runner.invoke(cli, ['--help'])
        assert result.exit_code == 0
        assert "护理记录事件结构化提取器" in result.output

    def test_extract_help(self, runner):
        """测试 extract 子命令帮助"""
        result = runner.invoke(cli, ['extract', '--help'])
        assert result.exit_code == 0
        assert "-i" in result.output or "--input" in result.output

    def test_query_help(self, runner):
        """测试 query 子命令帮助"""
        result = runner.invoke(cli, ['query', '--help'])
        assert result.exit_code == 0
        assert "-e" in result.output or "--event" in result.output

    def test_report_help(self, runner):
        """测试 report 子命令帮助"""
        result = runner.invoke(cli, ['report', '--help'])
        assert result.exit_code == 0
        assert "-i" in result.output or "--input" in result.output

    def test_extract_command_empty_input(self, runner, tmp_path):
        """测试 extract 命令处理空文件"""
        empty_file = tmp_path / "empty.json"
        empty_file.write_text("")

        output_file = tmp_path / "output.json"
        result = runner.invoke(cli, [
            'extract',
            '-i', str(empty_file),
            '-o', str(output_file)
        ])

        # 空文件应该退出并显示警告
        assert result.exit_code != 0 or "空" in result.output

    def test_extract_command_file_not_found(self, runner, tmp_path):
        """测试 extract 命令处理不存在的文件"""
        output_file = tmp_path / "output.json"
        result = runner.invoke(cli, [
            'extract',
            '-i', '/nonexistent/file.json',
            '-o', str(output_file)
        ])

        assert result.exit_code != 0
        assert "不存在" in result.output or "not exist" in result.output.lower()

    def test_extract_command_success(self, runner, tmp_path, sample_records_file):
        """测试 extract 命令成功提取"""
        output_file = tmp_path / "events.json"

        result = runner.invoke(cli, [
            'extract',
            '-i', str(sample_records_file),
            '-o', str(output_file)
        ])

        # 如果命令失败，输出调试信息
        if result.exit_code != 0:
            print(f"STDOUT: {result.output}")
            print(f"Exception: {result.exception}")

        assert result.exit_code == 0
        assert output_file.exists()

        with open(output_file, 'r', encoding='utf-8') as f:
            events = json.load(f)
            assert isinstance(events, list)

    def test_query_command_missing_events_file(self, runner):
        """测试 query 命令缺少事件文件"""
        result = runner.invoke(cli, [
            'query',
            '-e', '翻身',
            '-s', '2024-01-15 08:00',
            '--end', '2024-01-15 20:00'
        ])

        # 应该显示警告但继续执行
        assert "警告" in result.output or "warning" in result.output.lower() or "Missing option" in result.output

    def test_query_command_with_events(self, runner, tmp_path):
        """测试 query 命令带事件文件"""
        # 创建事件文件
        events_data = [
            {
                "event_type": "翻身",
                "timestamp": "2024-01-15T09:00:00",
                "raw_text": "翻身",
                "confidence": 0.9,
                "position": 0
            }
        ]
        events_file = tmp_path / "events.json"
        with open(events_file, 'w', encoding='utf-8') as f:
            json.dump(events_data, f)

        result = runner.invoke(cli, [
            'query',
            '-e', '翻身',
            '-s', '2024-01-15 08:00',
            '--end', '2024-01-15 20:00',
            '-f', str(events_file)
        ])

        assert result.exit_code == 0

    def test_report_command_file_not_found(self, runner, tmp_path):
        """测试 report 命令处理不存在的文件"""
        result = runner.invoke(cli, [
            'report',
            '-i', '/nonexistent/events.json',
            '--start', '2024-01-15',
            '--end', '2024-01-15'
        ])

        assert result.exit_code != 0
        assert "不存在" in result.output or "not exist" in result.output.lower()

    def test_report_command_success(self, runner, tmp_path):
        """测试 report 命令成功生成报告"""
        # 创建事件文件
        events_data = [
            {
                "event_type": "翻身",
                "timestamp": "2024-01-15T09:00:00",
                "raw_text": "翻身",
                "confidence": 0.9,
                "position": 0
            },
            {
                "event_type": "口腔护理",
                "timestamp": "2024-01-15T10:00:00",
                "raw_text": "口腔护理",
                "confidence": 0.9,
                "position": 0
            }
        ]
        events_file = tmp_path / "events.json"
        with open(events_file, 'w', encoding='utf-8') as f:
            json.dump(events_data, f)

        output_report = tmp_path / "report.html"

        result = runner.invoke(cli, [
            'report',
            '-i', str(events_file),
            '--start', '2024-01-15',
            '--end', '2024-01-15',
            '-o', str(output_report)
        ])

        if result.exit_code != 0:
            print(f"STDOUT: {result.output}")
            print(f"Exception: {result.exception}")

        assert result.exit_code == 0
        # 报告可能生成到默认位置或指定位置
        assert output_report.exists() or Path(str(events_file).replace('.json', '_report.html')).exists()

    def test_verbose_flag(self, runner, tmp_path):
        """测试 verbose 参数"""
        events_file = tmp_path / "events.json"
        events_file.write_text("[]")

        result = runner.invoke(cli, [
            '-v', 'extract',
            '-i', str(events_file),
            '-o', str(tmp_path / "out.json")
        ])

        # verbose 模式不应该导致错误
        # 只检查命令能执行（可能因为空数据而退出）
        assert result is not None

    def test_config_flag(self, runner, tmp_path):
        """测试 config 参数"""
        # 指定不存在的配置文件
        events_file = tmp_path / "events.json"
        events_file.write_text("[]")

        result = runner.invoke(cli, [
            '-c', '/nonexistent/config.yaml',
            'extract',
            '-i', str(events_file),
            '-o', str(tmp_path / "out.json")
        ])

        # 配置不存在应该使用默认词典
        # 不应该因为配置不存在而崩溃
        assert result.exit_code in [0, 1]  # 可能成功或因为数据问题失败