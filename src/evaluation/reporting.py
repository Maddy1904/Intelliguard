"""Portable JSON, PDF, and publication-ready static figures."""
import json
from pathlib import Path
from xml.sax.saxutils import escape
import pandas as pd

def pdf_report(summary: dict, output: Path) -> None:
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table
    from reportlab.lib.styles import getSampleStyleSheet
    styles = getSampleStyleSheet()
    story = [Paragraph('IntelliGuard - analytical report', styles['Title']),
             Paragraph(escape(str(summary['provenance'])), styles['Normal']), Spacer(1, 12)]
    rows = [['Model', 'Precision', 'Recall', 'F1', 'Event recall']]
    for name, metrics in summary['models'].items():
        rows.append([name] + [str(round(metrics[k], 4)) if metrics.get(k) is not None else 'N/A'
                              for k in ['precision', 'recall', 'f1', 'event_detection_rate']])
    story += [Table(rows, repeatRows=1), Spacer(1, 12),
              Paragraph('Scores indicate deviation, not failure probability. Event recall uses emitted alerts after persistence and cooldown. Results apply only to this run and dataset.', styles['Normal'])]
    SimpleDocTemplate(str(output)).build(story)

def export_report(summary: dict, directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / 'summary.json').write_text(json.dumps(summary, indent=2, allow_nan=False))
    table = pd.DataFrame({k: {m: v for m, v in result.items() if isinstance(v, (int, float)) or v is None}
                          for k, result in summary['models'].items()}).T
    table.to_csv(directory / 'comparison.csv')
    pdf_report(summary, directory / 'report.pdf')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 4))
    table[['precision', 'recall', 'f1']].plot.bar(ax=ax)
    ax.set_ylim(0, 1)
    ax.set_title(f"{summary['dataset']} | {summary['provenance']}", fontsize=10)
    ax.set_ylabel('Point-level metric')
    fig.tight_layout()
    fig.savefig(directory / 'comparison.png', dpi=240)
    fig.savefig(directory / 'comparison.svg')
    plt.close(fig)

def eda(frame, directory: Path):
    from src.data_ingestion.loader import sensor_columns
    import plotly.express as px
    directory.mkdir(parents=True, exist_ok=True)
    numeric = frame[sensor_columns(frame)]
    numeric.describe().to_csv(directory / 'statistics.csv')
    numeric.corr().to_csv(directory / 'correlations.csv')
    px.imshow(numeric.corr(), title='Sensor correlations (EDA, not causal evidence)').write_html(directory / 'correlation.html', include_plotlyjs=True)
    sample = frame.iloc[::max(1, len(frame)//3000)]
    px.line(sample, x='timestamp', y=list(numeric.columns[:6]), title='Sampled time series; raw anomalies preserved').write_html(directory / 'timeseries.html')
    px.histogram(sample, x=numeric.columns[0], title='Sensor distribution').write_html(directory / 'distribution.html')
    mode = next((c for c in ['COMP', 'mode'] if c in frame), None)
    if mode:
        frame[mode].value_counts(dropna=False).to_csv(directory / 'operating_modes.csv')
