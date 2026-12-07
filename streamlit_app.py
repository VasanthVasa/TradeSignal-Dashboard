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
page=st.sidebar.radio('Explore',['Overview','Market coverage','Insider analytics','Institutional analytics','Combined signals','SEC monitor','Performance','Pipeline & lineage'])
if page=='Overview':
 for c,(label,v) in zip(st.columns(4),[('Source records','192.25M'),('Stock & ETF tickers','13,405'),('Insider events','3.28M'),('Institutional changes','74.44M')]): c.metric(label,v)
 a=pd.DataFrame({'Source':['SEC Insider (2006–2026)','SEC 13F (2013–2026)','Stock Prices (1962–2026)'],'Records':[37937561,125937801,28380357]}); st.plotly_chart(px.bar(a,x='Source',y='Records',color='Source'),use_container_width=True)
 st.caption('Stock prices cover 1962–2026; the main research period is 2006–2026. SEC 13F years refer to filing archive coverage. 2026 is partial-year data.')
 st.write('137 SEC archives • 18.87 GiB extracted • 45 catalog tables. Counts are source table rows, not unique trades.')
elif page=='Market coverage':
 a=df('stock_return_coverage'); h=st.selectbox('Trading sessions',[1,7,30,90]); st.plotly_chart(annual_chart(px.line(a,x='year',y=f'coverage_percent_{h}d',markers=True,title='Abnormal return coverage (%)'),2006,2026),use_container_width=True); st.dataframe(a,use_container_width=True)
 st.caption('Raw market price series excluded from public distribution; price adjustment remains unverified.')
elif page in ['Insider analytics','Institutional analytics']:
 insider=page.startswith('Insider'); a=df('insider_watchlist_summary' if insider else 'institutional_watchlist_summary'); cat='direction' if insider else 'change_type'; ticker=st.selectbox('Ticker',sorted(a.ticker.unique())); h=st.selectbox('Trading sessions',[1,7,30,90]); a=a[a.ticker==ticker]; st.plotly_chart(annual_chart(px.bar(a,x='year',y='records',color=cat,barmode='group',title='Reported event counts'),2006 if insider else 2013,2026),use_container_width=True); st.plotly_chart(annual_chart(px.line(a,x='year',y=f'mean_ar_{h}d_pct',color=cat,markers=True,title='Exploratory mean abnormal return (%)'),2006 if insider else 2013,2026),use_container_width=True); st.dataframe(a,use_container_width=True); st.warning('Returns are exploratory: historical identity and corporate-action adjustments are unverified; extreme price anomalies and missing matches may bias results.')
 if not insider:
  b=df('institutional_change_summary'); st.plotly_chart(annual_chart(px.bar(b,x='year',y='records',color='change_type',title='All institutional position changes'),2013,2026),use_container_width=True)
elif page=='Combined signals':
 a=df('dashboard_aggregations'); a=a[a.dataset=='COMBINED']; st.plotly_chart(annual_chart(px.bar(a,x='event_year',y='records',color='category',title='Combined signal records by exported category'),2013,2026),use_container_width=True); st.dataframe(a,use_container_width=True); st.caption('Co-occurrence is not causation; categories are shown as exported.')
elif page=='SEC monitor':
 a=df('filings'); st.metric('Processed filings in snapshot',len(a)); forms=st.multiselect('Form',sorted(a.form.unique()),default=sorted(a.form.unique())); st.dataframe(a[a.form.isin(forms)],use_container_width=True,hide_index=True); st.subheader('Verified institutional replay'); st.write(d['replay']['manager_name'],d['replay']['report_date']); st.dataframe(pd.DataFrame(d['replay']['changes']),hide_index=True); st.markdown('[Original SEC filing]('+d['replay']['filing_url']+')'); st.caption('Replay of a previously published filing, not a new live alert.')
elif page=='Performance':
 a=df('spark'); st.plotly_chart(px.bar(a,x='experiment',y=['baseline_median_seconds','optimized_median_seconds'],barmode='group',title='Spark median runtime (seconds)'),use_container_width=True); st.dataframe(a,hide_index=True); b=df('athena'); st.plotly_chart(px.bar(b,x='experiment',y=['baseline_median_mb','optimized_median_mb'],barmode='group',title='Athena median scan (MB)'),use_container_width=True); st.dataframe(b,hide_index=True); st.caption('Three repetitions per variant. Partitioning reduced scan bytes but increased runtime. Cache materialization excluded from cached query timing.')
else:
 st.subheader('Historical batch workflow'); st.graphviz_chart('digraph { rankdir=LR; Sources -> Bronze -> Silver -> Gold -> Catalog -> Athena; }'); st.subheader('Near-real-time workflow'); st.graphviz_chart('digraph { rankdir=LR; EventBridge -> Discovery -> SQS -> Processor -> SNS; Processor -> S3; Gold -> Processor; DynamoDB -> Processor; Finnhub -> Processor; }'); st.subheader('Logical dataset lineage'); st.graphviz_chart('digraph { rankdir=LR; insider_transactions -> insider_analytics; institutional_holdings -> quarterly_positions -> holdings_changes -> institutional_return_analytics; CUSIP_mapping -> institutional_return_analytics; stock_prices -> stock_returns; stock_returns -> insider_analytics; stock_returns -> institutional_return_analytics; insider_analytics -> insider_clusters -> combined_signals; institutional_return_analytics -> combined_signals; combined_signals -> dashboard_aggregations; }'); st.write('Individual Glue jobs completed; Step Functions deployed and definition validated, full execution not tested. Insider and institutional replay emails verified. EventBridge last known disabled. Diagrams are logical lineage, not automatically captured execution traces.')
