"""CLI 主入口 - 护理记录事件结构化提取器"""
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table

from .dictionary_loader import DictionaryLoader
from .text_preprocessor import TextPreprocessor
from .time_extractor import TimeExtractor
from .event_extractor import NursingEventExtractor
from .coverage_calculator import CoverageCalculator

console = Console()


def load_extractor_config(config_path: Optional[str] = None):
    """加载提取器配置"""
    if config_path is None:
        dict_path = Path(__file__).parent.parent / "data" / "nursing_terms.yaml"
    else:
        dict_path = Path(config_path)

    dict_loader = DictionaryLoader(str(dict_path))
    text_preprocessor = TextPreprocessor()
    time_extractor = TimeExtractor()
    extractor = NursingEventExtractor(dict_loader, time_extractor)
    return extractor, dict_loader


@click.group()
@click.option('--verbose', '-v', is_flag=True, help='显示详细日志')
@click.option('--config', '-c', type=str, help='指定词典配置文件路径')
@click.pass_context
def cli(ctx, verbose, config):
    """护理记录事件结构化提取器

    从护理记录自由文本中提取护理事件，生成结构化时间线和覆盖率报告。
    """
    ctx.ensure_object(dict)
    ctx.obj['verbose'] = verbose
    ctx.obj['config'] = config


@cli.command()
@click.option('--input', '-i', 'input_file', required=True, type=str, help='输入护理记录文件路径')
@click.option('--output', '-o', 'output_file', required=True, type=str, help='输出JSON文件路径')
@click.pass_context
def extract(ctx, input_file, output_file):
    """提取护理事件

    从输入文件中读取护理记录，提取事件并输出到JSON文件。
    """
    verbose = ctx.obj['verbose']
    config_path = ctx.obj['config']

    console.print(f"[cyan]开始提取护理事件...[/cyan]")
    console.print(f"输入文件: {input_file}")
    console.print(f"输出文件: {output_file}")

    try:
        # 加载提取器
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("加载配置和词典...", total=None)

            extractor, dict_loader = load_extractor_config(config_path)

            # 读取输入文件
            progress.update(task, description="读取输入文件...")
            input_path = Path(input_file)
            if not input_path.exists():
                console.print(f"[red]错误: 输入文件不存在: {input_file}[/red]")
                sys.exit(1)

            with open(input_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()

            if not content:
                console.print("[yellow]警告: 输入文件为空[/yellow]")
                sys.exit(0)

            # 解析输入（支持JSON或纯文本）
            try:
                data = json.loads(content)
                if isinstance(data, list):
                    records = data
                elif isinstance(data, dict):
                    records = [data]
                else:
                    console.print("[red]错误: 无法解析输入文件格式[/red]")
                    sys.exit(1)
            except json.JSONDecodeError:
                # 纯文本格式
                records = [{'content': content, 'record_time': datetime.now().isoformat()}]

            # 提取事件
            progress.update(task, description="提取护理事件...")
            all_events = []

            with Progress(
                BarColumn(),
                TaskProgressColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress_bar:
                # 添加任务
                extract_task = progress_bar.add_task(
                    f"处理记录 ({len(records)} 条)",
                    total=len(records)
                )
                for i, record in enumerate(records):
                    if isinstance(record, dict):
                        text = record.get('content', '')
                        base_time_str = record.get('record_time')
                    else:
                        text = str(record)
                        base_time_str = None

                    if base_time_str:
                        try:
                            base_time = datetime.fromisoformat(base_time_str.replace('Z', '+00:00'))
                        except:
                            base_time = datetime.now()
                    else:
                        base_time = datetime.now()

                    events = extractor.extract(text, base_time)
                    for event in events:
                        event_dict = {
                            'event_type': event.event_type,
                            'timestamp': event.timestamp.isoformat() if event.timestamp else None,
                            'raw_text': event.raw_text,
                            'confidence': event.confidence,
                            'position': event.position,
                        }
                        all_events.append(event_dict)

                    progress_bar.update(extract_task, advance=1)

            # 输出结果
            progress.update(task, description="保存结果...")
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(all_events, f, ensure_ascii=False, indent=2)

            console.print(f"[green]✓ 提取完成，共 {len(all_events)} 个事件[/green]")
            console.print(f"[green]✓ 结果已保存到: {output_file}[/green]")

    except Exception as e:
        console.print(f"[red]错误: {str(e)}[/red]")
        if verbose:
            import traceback
            console.print(traceback.format_exc())
        sys.exit(1)


@cli.command()
@click.option('--event', '-e', 'event_type', required=True, type=str, help='护理事件类型')
@click.option('--start', '-s', 'start_time', required=True, type=str, help='开始时间 (YYYY-MM-DD HH:MM)')
@click.option('--end', '-E', 'end_time', required=True, type=str, help='结束时间 (YYYY-MM-DD HH:MM)')
@click.option('--events-file', '-f', type=str, help='事件JSON文件路径')
@click.pass_context
def query(ctx, event_type, start_time, end_time, events_file):
    """查询护理行为覆盖率

    查询指定时间段内某类护理行为的执行覆盖率。
    """
    verbose = ctx.obj['verbose']
    config_path = ctx.obj['config']

    console.print(f"[cyan]查询覆盖率...[/cyan]")
    console.print(f"事件类型: {event_type}")
    console.print(f"时间段: {start_time} 至 {end_time}")

    try:
        # 解析时间
        start_dt = datetime.strptime(start_time, '%Y-%m-%d %H:%M')
        end_dt = datetime.strptime(end_time, '%Y-%m-%d %H:%M')

        # 加载事件数据
        if events_file:
            events_path = Path(events_file)
            if not events_path.exists():
                console.print(f"[red]错误: 事件文件不存在: {events_file}[/red]")
                sys.exit(1)
            with open(events_path, 'r', encoding='utf-8') as f:
                events_data = json.load(f)
        else:
            console.print("[yellow]警告: 未提供事件文件，请使用 -f 参数指定[/yellow]")
            events_data = []

        # 创建覆盖率计算器
        extractor, dict_loader = load_extractor_config(config_path)
        calculator = CoverageCalculator()

        # 获取事件类型列表
        event_types = dict_loader.get_all_event_types()

        # 计算覆盖率
        events_for_coverage = []
        from .event_extractor import NursingEvent
        from datetime import datetime as dt

        for e in events_data:
            if isinstance(e, dict):
                ts = e.get('timestamp')
                if ts:
                    try:
                        timestamp = dt.fromisoformat(ts.replace('Z', '+00:00'))
                    except:
                        timestamp = end_dt
                else:
                    timestamp = end_dt
                event = NursingEvent(
                    event_type=e.get('event_type', ''),
                    timestamp=timestamp,
                    raw_text=e.get('raw_text', ''),
                    confidence=e.get('confidence', 0.0),
                    position=e.get('position', 0),
                    end_position=e.get('position', 0) + len(e.get('raw_text', '')),
                    matched_keywords=[]
                )
                events_for_coverage.append(event)

        # 计算指定事件类型的覆盖率
        report = calculator.calculate(start_dt, end_dt, events_for_coverage, None)

        # 显示结果
        table = Table(title=f"护理行为覆盖率报告 - {event_type}")
        table.add_column("指标", style="cyan")
        table.add_column("值", style="green")

        target_coverage = None
        if event_type in report.coverages:
            coverage_data = report.coverages[event_type]
            table.add_row("实际执行次数", str(coverage_data.actual_count))
            table.add_row("预期次数", str(int(coverage_data.expected_count)))
            rate = coverage_data.coverage_rate * 100
            table.add_row("覆盖率", f"{rate:.1f}%")
            table.add_row("状态", "[red]未达标[/red]" if coverage_data.missing_flag else "[green]达标[/green]")

        console.print(table)

    except Exception as e:
        console.print(f"[red]错误: {str(e)}[/red]")
        if verbose:
            import traceback
            console.print(traceback.format_exc())
        sys.exit(1)


@cli.command()
@click.option('--input', '-i', 'input_file', required=True, type=str, help='事件JSON文件路径')
@click.option('--start', required=True, type=str, help='开始时间 (YYYY-MM-DD)')
@click.option('--end', required=True, type=str, help='结束时间 (YYYY-MM-DD)')
@click.option('--output', '-o', type=str, help='输出HTML报告路径')
@click.pass_context
def report(ctx, input_file, start, end, output):
    """生成覆盖率HTML报告

    读取事件JSON文件，生成可视化HTML覆盖率报告。
    """
    verbose = ctx.obj['verbose']
    config_path = ctx.obj['config']

    console.print(f"[cyan]生成覆盖率报告...[/cyan]")
    console.print(f"输入文件: {input_file}")
    console.print(f"时间段: {start} 至 {end}")

    try:
        # 读取事件数据
        events_path = Path(input_file)
        if not events_path.exists():
            console.print(f"[red]错误: 事件文件不存在: {input_file}[/red]")
            sys.exit(1)

        with open(events_path, 'r', encoding='utf-8') as f:
            events_data = json.load(f)

        # 解析时间
        start_dt = datetime.strptime(start, '%Y-%m-%d')
        end_dt = datetime.strptime(end, '%Y-%m-%d')
        end_dt = end_dt.replace(hour=23, minute=59, second=59)

        # 创建覆盖率计算器
        extractor, dict_loader = load_extractor_config(config_path)
        calculator = CoverageCalculator()

        # 转换事件
        events_for_coverage = []
        from .event_extractor import NursingEvent

        for e in events_data:
            if isinstance(e, dict):
                ts = e.get('timestamp')
                if ts:
                    try:
                        timestamp = datetime.fromisoformat(ts.replace('Z', '+00:00'))
                    except:
                        timestamp = end_dt
                else:
                    timestamp = end_dt
                event = NursingEvent(
                    event_type=e.get('event_type', ''),
                    timestamp=timestamp,
                    raw_text=e.get('raw_text', ''),
                    confidence=e.get('confidence', 0.0),
                    position=e.get('position', 0),
                    end_position=e.get('position', 0) + len(e.get('raw_text', '')),
                    matched_keywords=[]
                )
                events_for_coverage.append(event)

        # 计算覆盖率
        report = calculator.calculate(start_dt, end_dt, events_for_coverage, None)
        summary = calculator.get_summary(report)

        # 生成HTML报告
        html_content = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>护理行为覆盖率报告</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; margin: 40px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
        h1 {{ color: #333; border-bottom: 2px solid #0066cc; padding-bottom: 15px; }}
        .summary {{ display: flex; gap: 20px; margin: 20px 0; }}
        .summary-card {{ flex: 1; background: #f0f7ff; padding: 20px; border-radius: 8px; text-align: center; }}
        .summary-card .value {{ font-size: 2em; font-weight: bold; color: #0066cc; }}
        .summary-card .label {{ color: #666; margin-top: 5px; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th {{ background: #0066cc; color: white; padding: 12px; text-align: left; }}
        td {{ padding: 12px; border-bottom: 1px solid #ddd; }}
        tr:hover {{ background: #f5f5f5; }}
        .status达标 {{ color: #28a745; font-weight: bold; }}
        .status未达标 {{ color: #dc3545; font-weight: bold; }}
        .chart-container {{ margin: 30px 0; }}
        .time-range {{ color: #666; margin: 10px 0; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 护理行为覆盖率报告</h1>
        <div class="time-range">统计时段：{start} 至 {end}</div>

        <div class="summary">
            <div class="summary-card">
                <div class="value">{summary.get('total_actual', 0)}</div>
                <div class="label">实际执行次数</div>
            </div>
            <div class="summary-card">
                <div class="value">{summary.get('total_expected', 0)}</div>
                <div class="label">预期次数</div>
            </div>
            <div class="summary-card">
                <div class="value">{summary.get('overall_rate', 0):.1f}%</div>
                <div class="label">整体覆盖率</div>
            </div>
            <div class="summary-card">
                <div class="value">{len(summary.get('missing_types', []))}</div>
                <div class="label">未达标项目</div>
            </div>
        </div>

        <div class="chart-container">
            <canvas id="coverageChart" height="100"></canvas>
        </div>

        <h2>详细数据</h2>
        <table>
            <thead>
                <tr>
                    <th>护理行为类型</th>
                    <th>实际次数</th>
                    <th>预期次数</th>
                    <th>覆盖率</th>
                    <th>状态</th>
                </tr>
            </thead>
            <tbody>
"""

        event_labels = []
        coverage_values = []
        for event_type, data in report.coverages.items():
            rate = data.coverage_rate * 100
            missing = data.missing_flag
            status_class = "未达标" if missing else "达标"
            status_html = f'<span class="status{status_class}">{status_class}</span>'

            event_labels.append(event_type)
            coverage_values.append(rate)

            html_content += f"""
                <tr>
                    <td>{event_type}</td>
                    <td>{data.actual_count}</td>
                    <td>{int(data.expected_count)}</td>
                    <td>{rate:.1f}%</td>
                    <td>{status_html}</td>
                </tr>
"""

        html_content += """
            </tbody>
        </table>
    </div>

    <script>
        const ctx = document.getElementById('coverageChart').getContext('2d');
        new Chart(ctx, {
            type: 'bar',
            data: {
                labels: """ + str(event_labels) + """,
                datasets: [{
                    label: '覆盖率 (%)',
                    data: """ + str(coverage_values) + """,
                    backgroundColor: coverage_values.map(v => v >= 80 ? '#28a745' : '#dc3545'),
                    borderRadius: 4
                }]
            },
            options: {
                responsive: true,
                scales: {
                    y: { beginAtZero: true, max: 100 }
                },
                plugins: {
                    legend: { display: false }
                }
            }
        });
    </script>
</body>
</html>
"""

        # 保存报告
        if output is None:
            output = input_file.replace('.json', '_report.html')

        output_path = Path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        console.print(f"[green]✓ 报告已生成: {output}[/green]")

    except Exception as e:
        console.print(f"[red]错误: {str(e)}[/red]")
        if verbose:
            import traceback
            console.print(traceback.format_exc())
        sys.exit(1)


if __name__ == '__main__':
    cli()