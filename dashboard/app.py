"""Seven-page industrial dashboard; all indicators derive from run artifacts."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import json
import os
import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from src.settings import ROOT
from src.predictive_maintenance.condition import condition_summary, downtime_scenario

st.set_page_config(page_title='IntelliGuard', page_icon='🛡️', layout='wide')
st.markdown('<style>.block-container{padding-top:2rem}div[data-testid="stMetric"]{background:#122136;border:1px solid #26364c;padding:16px;border-radius:8px}</style>', unsafe_allow_html=True)
st.title('IntelliGuard')
st.caption('INTELLIGENT PLC ANALYTICS  /  PASSIVE MONITORING  /  HISTORICAL SIMULATION')
paths = sorted((ROOT / 'reports/runs').glob('*/summary.json'), key=lambda p: ('-full-' in p.parent.name, p.stat().st_mtime), reverse=True)
if not paths:
    st.info('No experiments yet. Run: python -m scripts.run_experiment --mode quick')
    st.stop()
path = st.sidebar.selectbox('Independent experiment', paths, format_func=lambda p: p.parent.name)
summary = json.loads(path.read_text())
directory = path.parent
st.sidebar.warning(summary['provenance'])
pages = ['Executive Overview', 'Live Sensor Monitoring', 'Anomaly Detection', 'Predictive Maintenance',
         'Cybersecurity Monitoring', 'Model Performance', 'Reports and Export']
page = st.sidebar.radio('Workspace', pages)
model = st.sidebar.selectbox('Detector', list(summary['models']))
threshold = summary['models'][model]['threshold']
api = os.getenv('INTELLIGUARD_API', 'http://127.0.0.1:8000')

@st.cache_data
def load_predictions(filename, modified):
    return pd.read_parquet(filename)

all_data = load_predictions(directory / 'predictions.parquet', (directory / 'predictions.parquet').stat().st_mtime)
simulation = st.sidebar.toggle('Live replay view', value=False)
speed = st.sidebar.select_slider('Playback speed', options=[1, 10, 50, 100], value=10)
periods = {'Beginning of test': all_data.timestamp.iloc[0]}
normal = all_data.loc[all_data.label == 0, 'timestamp']
if len(normal): periods['Normal-labelled period'] = normal.iloc[0]
for i, event in enumerate(summary['models'][model]['events']):
    periods[f'Labelled event {i+1}'] = pd.Timestamp(event['start'])
period = st.sidebar.selectbox('Replay start period (historical labels)', list(periods))
custom_time = st.sidebar.text_input('Optional timestamp', value='')

def api_call(action, body=None):
    try:
        response = requests.post(api + '/simulation/' + action, json=body, timeout=15)
        response.raise_for_status()
        st.sidebar.success(response.json()['state'])
    except (requests.RequestException, ValueError) as exc:
        st.sidebar.error(f'API unavailable or rejected request: {exc}')

if st.sidebar.button('Start selected period'):
    api_call('start', {'run_id': summary['run_id'], 'speed': speed,
                       'timestamp': custom_time or str(periods[period])})
for action in ['pause', 'resume', 'stop', 'reset']:
    if st.sidebar.button(action.title()): api_call(action)

@st.fragment(run_every=2 if simulation else None)
def content():
    data = all_data
    if simulation:
        try:
            response = requests.get(api + '/simulation/readings', params={'limit': 3000}, timeout=10)
            response.raise_for_status()
            data = pd.DataFrame(response.json()['items'])
            if data.empty:
                st.info('Start replay to receive observations. No future readings are displayed.')
                return
            data['timestamp'] = pd.to_datetime(data.timestamp)
            # A shared local API has one replay; verify its run before displaying.
            status = requests.get(api + '/simulation/status', timeout=10).json()
            if status.get('run_id') != summary['run_id']:
                st.warning('The API is replaying a different experiment. Start the selected period for this run.')
                return
            st.caption(f"Historical replay • {status['state']} • {status.get('speed')}x")
        except (requests.RequestException, ValueError, KeyError) as exc:
            st.error(f'Start the backend: python -m uvicorn backend.main:app --host 127.0.0.1. Error: {exc}')
            return
    else:
        st.info('Historical analysis view: entire held-out test period. Enable Live replay view for time-limited monitoring.')
    scores = data[f'{model}__score']
    state = condition_summary(scores, threshold)
    alerts = json.loads((directory / 'alerts.json').read_text())
    alerts = [a for a in alerts if a['model'] == model and pd.Timestamp(a['timestamp']) <= data.timestamp.iloc[-1]]
    if page == 'Executive Overview':
        colors = {'Normal': '#22c55e', 'Warning': '#f59e0b', 'Critical': '#ef4444', 'Unknown': '#94a3b8'}
        st.markdown(f"### <span style='color:{colors[state['status']]}'>{state['status']}</span> condition indicator", unsafe_allow_html=True)
        cols = st.columns(4)
        cols[0].metric('Recent exceedance burden', f"{state['exceedance_fraction']:.0%}")
        cols[1].metric('Anomalous observations in view', int(data[f'{model}__prediction'].sum()))
        cols[2].metric('Emitted alerts in view', int(data[f'{model}__alert'].sum()))
        cols[3].metric('Priority', state['priority'])
        st.write('Source:', summary['dataset'], ' · Last observation:', str(data.timestamp.iloc[-1]))
        st.caption('Condition is the fraction of the last 30 scores exceeding the calibrated threshold: 0 normal; >0 warning; ≥50% critical. This policy is not validated physical health.')
        st.plotly_chart(px.line(data.tail(3000), x='timestamp', y=f'{model}__score'), use_container_width=True)
    elif page == 'Live Sensor Monitoring':
        sensors = [c for c in data if c.startswith('sensor__')]
        selected = st.multiselect('Sensors', sensors, default=sensors[:2])
        length = st.slider('Most recent observations', 10, max(11, min(len(data), 10000)), min(len(data), 500))
        if selected:
            figure = px.line(data.tail(length), x='timestamp', y=selected)
            if len(selected) == 1:
                bounds = summary.get('sensor_baselines', {}).get(selected[0].removeprefix('sensor__'))
                if bounds:
                    figure.add_hline(y=bounds['low'], line_color='#f59e0b', annotation_text='Training envelope low')
                    figure.add_hline(y=bounds['high'], line_color='#f59e0b', annotation_text='Training envelope high')
                    figure.add_hline(y=bounds['mean'], line_color='#38bdf8', annotation_text='Training mean')
            st.plotly_chart(figure, use_container_width=True)
        st.caption('Select one sensor for training-envelope overlays. Raw sensor units differ; learned envelopes are not engineering safety limits.')
        st.dataframe(data[['timestamp'] + selected].tail(20), use_container_width=True)
    elif page == 'Anomaly Detection':
        plot = px.line(data.iloc[::max(1, len(data)//5000)], x='timestamp', y=f'{model}__score')
        plot.add_hline(y=threshold, line_color='#f59e0b', annotation_text='Normal-validation threshold')
        st.plotly_chart(plot, use_container_width=True)
        if alerts:
            selected = st.selectbox('Investigate emitted alert', range(len(alerts)), format_func=lambda i: alerts[i]['timestamp'])
            st.json(alerts[selected])
        else: st.info('No emitted alerts in this period.')
    elif page == 'Predictive Maintenance':
        if summary['dataset'] != 'metro':
            st.info('Select an independent MetroPT experiment for maintenance analysis.')
            return
        st.write(state)
        st.plotly_chart(px.line(pd.DataFrame({'timestamp': data.timestamp, 'trailing_score_mean': scores.rolling(30, min_periods=1).mean()}), x='timestamp', y='trailing_score_mean'), use_container_width=True)
        st.dataframe(pd.read_csv(ROOT / 'configs/metro_failures.csv'))
        st.warning('Four reported failure intervals. Supervised risk calibration and RUL are not validated. Recommendations require operator review.')
        if 'early_warning' in summary['models'][model]: st.json(summary['models'][model]['early_warning'])
        hours = st.number_input('Assumed downtime hours', min_value=0., value=1.)
        hourly = st.number_input('User-provided cost per hour (currency units)', min_value=0., value=0.)
        st.metric('Scenario downtime cost, not achieved savings', downtime_scenario(hours, hourly))
    elif page == 'Cybersecurity Monitoring':
        if summary['dataset'] != 'hai':
            st.info('Select HAI. MetroPT failures do not validate attack classification.')
            return
        st.warning('Process deviations are potential security evidence, not proof of compromise.')
        st.plotly_chart(px.scatter(data.iloc[::max(1, len(data)//5000)], x='timestamp', y=f'{model}__score', color='label', title='Historical ground truth overlay; labels never enter model features'), use_container_width=True)
        st.dataframe(pd.DataFrame(alerts)[['timestamp', 'severity', 'classification']] if alerts else pd.DataFrame())
        if alerts: st.json(alerts[-1])
    elif page == 'Model Performance':
        st.caption('Final held-out evaluation. This page deliberately shows completed historical results, including in replay mode.')
        metrics = summary['models'][model]
        cols = st.columns(3)
        for col, key in zip(cols, ['precision', 'recall', 'f1']): col.metric(key, f'{metrics[key]:.3f}')
        st.plotly_chart(px.imshow(metrics['confusion_matrix'], x=['Normal', 'Event'], y=['Normal', 'Event'], text_auto=True, labels={'x': 'Predicted', 'y': 'Actual'}), use_container_width=True)
        curve = metrics['pr_curve']
        if curve['recall']: st.plotly_chart(px.line(x=curve['recall'], y=curve['precision'], labels={'x':'Recall', 'y':'Precision'}), use_container_width=True)
        st.dataframe(pd.read_csv(directory / 'comparison.csv', index_col=0))
        st.json({k:v for k,v in metrics.items() if k not in ('pr_curve','confusion_matrix')})
    else:
        st.write('Auditable experiment exports')
        for name in ['report.pdf', 'comparison.csv', 'summary.json', 'predictions.csv', 'alerts.json', 'comparison.svg']:
            st.download_button('Download ' + name, (directory / name).read_bytes(), file_name=name)
        st.json(summary['quality'])
        if 'distribution_drift' in summary: st.dataframe(pd.DataFrame(summary['distribution_drift']))
        st.write('Limitations', summary['limitations'])

content()
