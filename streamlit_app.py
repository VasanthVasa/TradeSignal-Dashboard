import json
from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px
st.set_page_config(page_title='TradeSignal',page_icon='📊',layout='wide')
d=json.loads(Path(__file__).with_name('dashboard_data.json').read_text())
def df(key): return pd.DataFrame(d[key])

def annual_chart(fig, start, end):
    fig.update_xaxes(type='linear', tickmode='array',
                     tickvals=list(range(start, end + 1)),
                     ticktext=[str(y) for y in range(start, end + 1)],
                     tickangle=-45, title_text='Year',
                     range=[start - 0.6, end + 0.6], automargin=True)
    fig.update_layout(margin=dict(b=85))
    return fig
st.title('TradeSignal | SEC Filing Intelligence')
st.caption('UMKC • Principles of Big Data Management • Group 4')
st.info('AWS export snapshot: '+d['exported_at']+' UTC offset shown. Not a live connection or investment recommendation.')
page=st.sidebar.radio('Explore',['Overview','Insider analytics','Institutional analytics','SEC monitor','Performance','Pipeline & lineage'])
if page=='Overview':
 for c,(label,v) in zip(st.columns(4),[('Source records','192.25M'),('Stock & ETF tickers','13,405'),('Insider events','3.28M'),('Institutional changes','74.44M')]): c.metric(label,v)
 a=pd.DataFrame({'Source':['SEC Insider (2006–2026)','SEC 13F (2013–2026)','Stock Prices (1962–2026)'],'Records':[37937561,125937801,28380357]}); st.plotly_chart(px.bar(a,x='Source',y='Records',color='Source'),use_container_width=True)
 st.caption('Stock prices cover 1962–2026; the main research period is 2006–2026. SEC 13F years refer to filing archive coverage. 2026 is partial-year data.')
 st.write('137 SEC archives • 18.87 GiB extracted • 45 catalog tables. Counts are source table rows, not unique trades.')
elif page in ['Insider analytics','Institutional analytics']:
 insider=page.startswith('Insider'); a=df('insider_watchlist_summary' if insider else 'institutional_watchlist_summary'); cat='direction' if insider else 'change_type'; ticker=st.selectbox('Ticker',sorted(a.ticker.unique())); h=st.selectbox('Trading sessions',[1,7,30,90]); a=a[a.ticker==ticker]; st.plotly_chart(annual_chart(px.bar(a,x='year',y='records',color=cat,barmode='group',title='Reported event counts'),2006 if insider else 2013,2026),use_container_width=True); st.plotly_chart(annual_chart(px.line(a,x='year',y=f'mean_ar_{h}d_pct',color=cat,markers=True,title='Exploratory mean abnormal return (%)'),2006 if insider else 2013,2026),use_container_width=True); st.dataframe(a,use_container_width=True); st.warning('Returns are exploratory: historical identity and corporate-action adjustments are unverified; extreme price anomalies and missing matches may bias results.')
 if not insider:
  b=df('institutional_change_summary'); st.plotly_chart(annual_chart(px.bar(b,x='year',y='records',color='change_type',title='All institutional position changes'),2013,2026),use_container_width=True)
elif page=='SEC monitor':
 a=df('filings'); st.metric('Processed filings in snapshot',len(a)); forms=st.multiselect('Form',sorted(a.form.unique()),default=sorted(a.form.unique())); st.dataframe(a[a.form.isin(forms)],use_container_width=True,hide_index=True); st.subheader('Verified institutional replay'); st.write(d['replay']['manager_name'],d['replay']['report_date']); st.dataframe(pd.DataFrame(d['replay']['changes']),hide_index=True); st.markdown('[Original SEC filing]('+d['replay']['filing_url']+')'); st.caption('Replay of a previously published filing, not a new live alert.')
elif page=='Performance':
 a=df('spark')
 labels={
  '01_csv_vs_parquet':('CSV vs Parquet','CSV','Parquet'),
  '02_partitioning':('Year partitioning','Unpartitioned Parquet','Year-partitioned Parquet'),
  '03_cache':('Caching','No Cache','With Cache'),
  '04_join_strategy':('Join strategy','Sort-Merge Join','Broadcast Hash Join'),
 }
 import plotly.graph_objects as go
 names=[labels.get(x,(x,'Baseline','Optimized')) for x in a['experiment']]
 fig=go.Figure()
 for i,(variant,column,color) in enumerate([
  ('Baseline','baseline_median_seconds','#0050B3'),
  ('Optimized','optimized_median_seconds','#55A9E8')
 ]):
  methods=[x[i+1] for x in names]
  fig.add_bar(name=variant,x=[x[0] for x in names],y=a[column],
              marker_color=color,text=methods,textposition='outside',
              cliponaxis=False,customdata=methods,
              hovertemplate='%{customdata}<br>%{y:.4f} seconds<extra></extra>')
 fig.update_layout(barmode='group',title='Spark median runtime (seconds)',
                   yaxis_title='Median runtime (seconds)',xaxis_title='Experiment',
                   uniformtext=dict(minsize=9,mode='show'),
                   yaxis=dict(range=[0,max(a['baseline_median_seconds'].max(),a['optimized_median_seconds'].max())*1.25]))
 st.plotly_chart(fig,use_container_width=True)
 display=a.copy()
 display['baseline_method']=[x[1] for x in names]
 display['optimized_method']=[x[2] for x in names]
 st.dataframe(display,hide_index=True)
 b=df('athena'); st.plotly_chart(px.bar(b,x='experiment',y=['baseline_median_mb','optimized_median_mb'],barmode='group',title='Athena median scan (MB)'),use_container_width=True); st.dataframe(b,hide_index=True); st.caption('Three repetitions per variant. Partitioning reduced scan bytes but increased runtime. Cache materialization excluded from cached query timing.')
else:
 st.subheader('Historical batch workflow'); st.graphviz_chart('digraph { rankdir=LR; Sources -> Bronze -> Silver -> Gold -> Catalog -> Athena; }'); st.subheader('Near-real-time workflow'); st.graphviz_chart('digraph { rankdir=LR; EventBridge -> Discovery -> SQS -> Processor -> SNS; Processor -> S3; Gold -> Processor; DynamoDB -> Processor; Finnhub -> Processor; }'); st.subheader('Logical dataset lineage'); st.graphviz_chart('digraph { rankdir=LR; insider_transactions -> insider_analytics; institutional_holdings -> quarterly_positions -> holdings_changes -> institutional_return_analytics; CUSIP_mapping -> institutional_return_analytics; stock_prices -> stock_returns; stock_returns -> insider_analytics; stock_returns -> institutional_return_analytics; insider_analytics -> insider_clusters -> combined_signals; institutional_return_analytics -> combined_signals; combined_signals -> dashboard_aggregations; }'); st.write('Individual Glue jobs completed; Step Functions deployed and definition validated, full execution not tested. Insider and institutional replay emails verified. EventBridge last known disabled. Diagrams are logical lineage, not automatically captured execution traces.')
