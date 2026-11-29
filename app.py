"""India Macro Monitor: responsive, category-filtered official-data dashboard."""
from __future__ import annotations
from datetime import datetime, timezone
import json
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from indicators import INDICATORS, BY_CODE, CATEGORIES, api_url
from refresh import refresh

st.set_page_config(page_title='India | Macro Monitor',page_icon='🇮🇳',layout='wide',initial_sidebar_state='collapsed')

st.markdown('''<style>
.block-container{padding-top:1.5rem;max-width:1320px}
.kpi-label{font-size:0.92rem;font-weight:650;letter-spacing:-.01em}
.kpi-value{font-weight:750;font-size:1.9rem;letter-spacing:-.04em}
.kpi-meta{font-size:.76rem;color:#838b99}
div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:16px}
.stButton button{border-radius:10px}
</style>''',unsafe_allow_html=True)

FILE=Path(__file__).resolve().parent/'data'/'snapshot.json'

@st.cache_data(ttl=86400,show_spinner=False)
def get_live():
    return refresh()

def load_snapshot():
    if not FILE.exists(): return None
    try: return json.loads(FILE.read_text(encoding='utf-8'))
    except (ValueError,OSError): return None

if 'snapshot' not in st.session_state:
    try:
        st.session_state.snapshot=get_live()
        st.session_state.data_status='Live retrieval successful'
    except Exception as exc:
        st.session_state.snapshot=load_snapshot()
        st.session_state.data_status=f'Live fetch unavailable: {exc}'

with st.container():
    st.markdown('### 🇮🇳 INDIA')
    st.title('Macro Monitor')
    st.write('**Is India sustaining growth while preserving price stability and external resilience?** Explore eight official annual indicators across economic growth, inflation and financing, and the external sector.')
    refresh_col,download_col=st.columns([1,4])
    with refresh_col:
        if st.button('↻ Refresh data',type='primary',use_container_width=True):
            get_live.clear()
            try:
                st.session_state.snapshot=get_live()
                st.session_state.data_status='Live retrieval successful'
                st.rerun()
            except Exception as exc:
                st.session_state.data_status=f'Refresh failed; retaining last successful data: {exc}'
    with download_col:
        st.caption('Data source: World Bank World Development Indicators (original providers include national statistical agencies and international organizations). Refreshes automatically every 24 hours and through the scheduled GitHub Actions workflow.')

snapshot=st.session_state.snapshot
if not snapshot:
    st.error('The World Bank API could not be reached, and no verified snapshot has been saved in GitHub yet.')
    st.markdown('Open **GitHub → Actions → Refresh official India indicators → Run workflow**, then reload this page after the successful run. The refresh job commits data/snapshot.json.')
    st.caption('No charts are shown without real observations; the application never invents values.')
    st.stop()

last_success=snapshot.get('last_successful_refresh_utc') or 'Unavailable (using previously verified snapshot)'
if last_success != 'Unavailable (using previously verified snapshot)':
    try:
        last_success=datetime.fromisoformat(last_success.replace('Z','+00:00')).strftime('%d %b %Y, %H:%M UTC')
    except (ValueError,TypeError):
        pass
st.caption(f'**Last successful retrieval:** {last_success}  •  **Retrieval status:** {st.session_state.data_status}  •  **Latest observation dates appear on each KPI.**')
if snapshot.get('fetch_errors'):
    with st.expander('Indicator retrieval diagnostics'):
        for code,message in snapshot['fetch_errors'].items():
            st.write(f'{BY_CODE[code].title if code in BY_CODE else code}: {message}')

category=st.segmented_control('Explore indicators',options=CATEGORIES,default='Growth',selection_mode='single')
if category is None: category='Growth'
section_descriptions={
 'Growth':'Output and production — are the major engines of expansion strengthening?',
 'Inflation & Rates':'Prices and financing costs — is inflation easing, and how expensive is borrowing?',
 'External Sector':'Currency, reserves, and current account — how resilient is India to external pressures?'
}
st.subheader(category)
st.caption(section_descriptions[category])

def df_for(ind):
    obj=snapshot['series'].get(ind.code)
    if obj is None: return pd.DataFrame(columns=['year','value','display','yoy','change_pp'])
    df=pd.DataFrame(obj['observations']).sort_values('year')
    df['display']=df['value']/1e9 if ind.code=='FI.RES.TOTL.CD' else df['value']
    df['yoy']=df['display'].pct_change(fill_method=None)*100
    df['change_pp']=df['display'].diff()
    return df

def fmt(value,unit):
    if unit.startswith('%'): return f'{value:+.2f}%' if value<0 else f'{value:.2f}%'
    return f'{value:,.2f}'

def delta_text(df,ind):
    if len(df)<2: return 'Prior-year comparison unavailable'
    if ind.transform=='yoy':
        v=df['yoy'].iloc[-1]
        return f'YoY {v:+.2f}%' if pd.notna(v) else 'YoY unavailable'
    if ind.transform=='pp_change': return f'YoY {df["change_pp"].iloc[-1]:+.2f} pp'
    return f'Previous year {df["display"].iloc[-2]:.2f}%'

def spark(df,ind):
    fig=go.Figure()
    tail=df.tail(14)
    fig.add_trace(go.Scatter(x=tail.year,y=tail.display,mode='lines+markers',line={'color':'#22b38e','width':2.7},
                             marker={'size':4},hovertemplate='%{x}: %{y:,.2f}<extra></extra>'))
    fig.update_layout(height=170,margin=dict(l=5,r=5,t=10,b=8),showlegend=False,
                      paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
                      xaxis={'showgrid':False,'tickformat':'d','nticks':4,'zeroline':False,'title':None},
                      yaxis={'showgrid':True,'gridcolor':'rgba(130,130,130,.12)','zeroline':False,'title':None},
                      font={'size':10})
    return fig

active=[i for i in INDICATORS if i.category==category]
cols=st.columns(len(active))
for col,ind in zip(cols,active):
    df=df_for(ind)
    with col:
        with st.container(border=True):
            st.markdown(f'<div class="kpi-label">{ind.title}</div>',unsafe_allow_html=True)
            if df.empty:
                st.warning('No verified observations')
                continue
            row=df.iloc[-1]
            st.markdown(f'<div class="kpi-value">{fmt(row.display,ind.unit)}</div>',unsafe_allow_html=True)
            st.caption(f'{ind.unit}  •  {delta_text(df,ind)}')
            st.plotly_chart(spark(df,ind),use_container_width=True,config={'displayModeBar':False},key='spark_'+ind.code)
            st.caption(f'World Bank WDI · Annual · Latest: {int(row.year)}')
            st.link_button('Source ↗',snapshot['series'][ind.code]['source_url'],use_container_width=True)

st.divider()
st.subheader('Historical Trends')
st.write('Explore the full history, compare years, and examine relationships among indicators. Use **Standardized comparison** for unlike units, or select **Original units** for a single series.')
controls=st.columns([2.2,1,1])
with controls[0]:
    options={i.title:i.code for i in INDICATORS}
    chosen=st.multiselect('Indicators',list(options.keys()),default=['Real GDP growth','Consumer inflation','USD/INR exchange rate'])
with controls[1]:
    view=st.selectbox('View', ['Standardized comparison','Original units'])
with controls[2]:
    years=st.selectbox('Sample', ['All (2000 onward)','Last 10 years','Last 5 years'])

if view=='Original units' and len(chosen)>1:
    st.info('Original units would be misleading on a shared axis. Select one indicator, or use standardized comparison.')
    chosen=chosen[:1]
if not chosen:
    st.info('Select an indicator above.')
else:
    fig=go.Figure()
    all_frames=[]
    for name in chosen:
        ind=BY_CODE[options[name]]
        df=df_for(ind)
        if df.empty: continue
        if years!='All (2000 onward)':
            n=10 if '10' in years else 5
            maxyear=max(df.year)
            df=df[df.year>=maxyear-n+1]
        if df.empty: continue
        raw=df['display']
        if view=='Standardized comparison':
            sd=raw.std(ddof=0)
            y=(raw-raw.mean())/sd if sd>0 else raw*0
            ylabel='Within-series z-score (standard deviations)'
        else:
            y=raw
            ylabel=ind.unit
        fig.add_trace(go.Scatter(x=df.year,y=y,customdata=raw,mode='lines+markers',name=name,
                                 hovertemplate='%{x}: %{customdata:,.3f} (source units)<extra>'+name+'</extra>'))
        all_frames.append(df.assign(indicator=name,unit=ind.unit))
    fig.update_layout(height=420,margin=dict(l=20,r=20,t=15,b=20),hovermode='x unified',
                      xaxis_title='Calendar year',yaxis_title=ylabel,
                      legend={'orientation':'h','y':1.12},xaxis={'tickformat':'d'})
    st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':True})
    if all_frames:
        downloaded=pd.concat(all_frames,ignore_index=True)
        st.download_button('Download selected historical series (CSV)',downloaded.to_csv(index=False).encode(),
                           'india_macro_historical.csv','text/csv')

st.divider()
st.subheader('Data catalog, latest dates, and verification')
rows=[]
for ind in INDICATORS:
    obj=snapshot['series'].get(ind.code,{})
    rows.append({'Indicator':ind.title,'Unit':ind.unit,'Frequency':'Annual',
                 'Latest observation':obj.get('latest_observation_year'),
                 'Source':'World Bank WDI','API code':ind.code,
                 'Verified against source':obj.get('verification',{}).get('status','Unavailable'),
                 'Transformation':ind.description})
st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
st.download_button('Download verified snapshot (JSON)',json.dumps(snapshot,indent=2).encode(),
                   'india_macro_verified_snapshot.json','application/json')
with st.expander('Methodology, currency convention, and refresh evidence'):
    st.markdown('''**Frequency:** Every displayed observation is annual. A yearly observation date (such as 2025) must not be confused with the daily refresh timestamp. Source releases can lag by one or more years.\n\n**YoY:** GDP, industrial growth, manufacturing growth, and CPI inflation are published as annual percentage changes by World Bank WDI. USD/INR and FX reserves are levels; their YoY changes use `(current / previous − 1) × 100`. Lending interest and the current-account ratio are expressed as annual rates/ratios; their changes are reported in **percentage points**, not percent growth. Reserves are scaled to USD billions by dividing published USD amounts by one billion.\n\n**Exchange rate:** INR per **1 USD** (annual average). A rising number means INR depreciation. This is **not** USD per INR.\n\n**Standardized comparison:** Each series is converted to a z-score within the selected sample: `(value − sample mean) / sample standard deviation`. It is *not* index rebasing and values are not in source units; hover reveals original units. No z-score chart should be interpreted as growth or percent change.\n\n**Refresh:** The Streamlit app attempts a live refresh on first uncached load and caches results for 24 hours. GitHub Actions runs `python refresh.py` daily and commits the successful snapshot and refresh log. The app's Refresh Data button forces a new retrieval. Refresh is only marked successful if all eight indicators have valid observations and one source value per indicator has been reconciled. Failures keep the previous successful data intact.\n\n**Verification:** The snapshot saves the exact latest source-reported year and value for each series, and a PASS flag from an equality check on the World Bank API response. For an independent check, open the matching official indicator URL (linked from each KPI) or re-run `python refresh.py --verify-only`. A successful scheduled GitHub Actions run and its refresh log are submission evidence.\n\n**Scope:** All data are official annual WDI observations, not RBI daily/weekly quotes. The lending rate is *not* an RBI repo rate. Missing observations are never filled with fabricated or interpolated values.''')
    st.code('python refresh.py\npython refresh.py --verify-only',language='bash')
    logfile=Path(__file__).resolve().parent/'data'/'refresh_log.jsonl'
    if logfile.exists():
        st.markdown('**Recent successful refresh logs**')
        st.code('\n'.join(logfile.read_text().splitlines()[-3:]),language='json')
    else:
        st.caption('No persisted scheduled refresh log yet. Run refresh.py or the GitHub Actions workflow.')
