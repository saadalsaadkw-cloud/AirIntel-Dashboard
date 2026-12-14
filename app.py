import streamlit as st
import pandas as pd
import requests
import plotly.graph_objects as go
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

st.set_page_config(page_title='AirIntel 3.0 | Airline Economics Intelligence', page_icon='✈️', layout='wide')
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap');
:root { color-scheme: dark; }
html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] { background: #071321 !important; color:#e7f1fb !important; font-family:'DM Sans',sans-serif !important; }
[data-testid="stHeader"] { background:rgba(7,19,33,.92) !important; }
[data-testid="stSidebar"] { background:#0d1b2f!important; border-right:1px solid #263a51!important; }
[data-testid="stSidebar"] * { color:#e2ecfa; }
.block-container {padding-top:1.2rem; padding-bottom:3rem; max-width:1400px;}
h1,h2,h3,h4 { font-family:'Space Grotesk','DM Sans',sans-serif !important; color:#edf7ff!important; letter-spacing:-.025em; }
h1 {font-weight:700!important;} p, label, .stCaption {color:#c6d6e8;}
[data-testid="stMetric"] {background:linear-gradient(148deg,#14283f,#0d2034); border:1px solid #29425c; padding:20px 22px; border-radius:18px; box-shadow:0 15px 34px rgba(0,0,0,.15); min-height:116px;}
[data-testid="stMetricLabel"] {color:#9db7d0 !important;font-size:.81rem!important;letter-spacing:.025em;}
[data-testid="stMetricValue"] {color:#f2faff!important;font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:clamp(1.25rem,2vw,2rem)!important;}
[data-testid="stMetricDelta"]{font-weight:650;}
[data-testid="stTabs"] [data-baseweb="tab-list"] {gap:8px;background:#101e30; padding:9px; border-radius:15px; border:1px solid #253a53;}
[data-testid="stTabs"] button[role="tab"] {border-radius:10px;color:#a8bed5;background:transparent;font-weight:600;padding:12px 15px;}
[data-testid="stTabs"] button[aria-selected="true"] {background:#1c3b56;color:#83e0f5;border-bottom-color:transparent;}
.stButton button[kind="primary"], .stButton button:hover {border-color:#48b7d9!important;}
.stButton button {border-radius:11px!important; border:1px solid #36516d!important; background:#172d46!important; color:#e2f6ff!important; font-weight:600!important;}
[data-testid="stExpander"] {border:1px solid #29425c!important;border-radius:15px!important;background:#101f32!important;}
[data-testid="stAlert"] {border-radius:14px!important;}
[data-testid="stDataFrame"] {border:1px solid #25415b;border-radius:12px;overflow:hidden;}
[data-testid="stVerticalBlockBorderWrapper"] {border-color:#2a415b!important;}
.stMarkdown a {color:#79d2ed!important;}
[data-testid="stSlider"] * {color:#dcefff;}
.hero {background:radial-gradient(circle at 90% 8%,rgba(45,176,217,.19),transparent 36%),linear-gradient(114deg,#102a43,#0d1d32 75%);border:1px solid #31506a;border-radius:23px;padding:36px 38px;margin:10px 0 22px;position:relative;overflow:hidden;}
.hero:after {content:'✈';position:absolute;right:28px;top:-42px;font-size:180px;opacity:.075;transform:rotate(-12deg);pointer-events:none;}
.hero .eyebrow,.eyebrow {font-size:.73rem;font-weight:800;letter-spacing:.19em;color:#66cfe9;text-transform:uppercase;}
.hero h1 {font-size:clamp(2.2rem,4vw,3.7rem);line-height:1.12;margin:.35rem 0 .6rem;color:#f4fbff!important;}
.hero p {color:#bbd0e2;font-size:1.04rem;max-width:820px;margin:0;line-height:1.65;}
.section-tag {margin:17px 0 10px;color:#7fd6ee;font-size:.78rem;letter-spacing:.14em;font-weight:800;text-transform:uppercase;}
.insight {background:linear-gradient(100deg,#17374a,#14283e);border:1px solid #316179;border-left:4px solid #63cde9;padding:19px 23px;border-radius:14px;margin:14px 0 20px;color:#e6f6ff;line-height:1.7;}
.source-strip {font-size:.8rem;color:#a8bdd2;background:#122338;border:1px solid #29435d;border-radius:11px;padding:10px 14px;margin:12px 0 20px;}
.presentation-kicker{font-size:.85rem;font-weight:800;letter-spacing:.16em;color:#69d5ef;text-transform:uppercase;}
.presentation-sub{font-size:1.3rem;line-height:1.6;color:#d6eaff;}
[data-testid="stProgress"] {margin:16px 0 10px;}
@media(max-width:780px){.hero{padding:22px 19px}.hero:after{display:none}.block-container{padding:1rem .65rem}[data-testid="stMetric"]{padding:12px}}
</style>""",unsafe_allow_html=True)

CHART_CYAN='#64d1ed'
CHART_VIOLET='#a48afa'
CHART_GRID='#263d52'

def chart_theme(fig, height=350):
    fig.update_layout(template='plotly_dark', paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)', font=dict(family='DM Sans, sans-serif',color='#d9e9f5',size=13),
        margin=dict(l=22,r=18,t=36,b=35),height=height,
        legend=dict(orientation='h',y=1.15,x=0,font=dict(size=12)),
        hoverlabel=dict(bgcolor='#193249',font_color='#f5fbff'),
        xaxis=dict(showgrid=False,zeroline=False,linecolor=CHART_GRID),
        yaxis=dict(gridcolor=CHART_GRID,zeroline=False,tickfont=dict(color='#9eb8ce')))
    return fig

def comparative_chart(periods, demand, capacity, suffix='B passenger/seat miles'):
    fig=go.Figure()
    fig.add_trace(go.Bar(name='Demand · RPM',x=periods,y=demand,marker_color=CHART_CYAN,
        hovertemplate='%{x}<br>RPM: %{y:,.2f}B<extra></extra>'))
    fig.add_trace(go.Bar(name='Capacity · ASM',x=periods,y=capacity,marker_color=CHART_VIOLET,
        hovertemplate='%{x}<br>ASM: %{y:,.2f}B<extra></extra>'))
    fig.update_layout(barmode='group',yaxis_title='Billions of miles',bargap=.42)
    return chart_theme(fig)

def eu_chart():
    fig=go.Figure(go.Bar(x=['2024','2025'],y=[1.04,1.09],marker_color=[CHART_VIOLET,CHART_CYAN],
        text=['1.04B','1.09B'],textposition='outside',textfont=dict(color='#effaff',size=16),
        hovertemplate='%{x}: %{y:.2f} billion<extra></extra>'))
    fig.update_layout(yaxis_title='Passengers (billions)',showlegend=False,yaxis_range=[0,1.24],bargap=.58)
    return chart_theme(fig,310)

def sentiment_chart(counts):
    colors={'Positive':'#58d6ab','Neutral':'#9eb7cb','Negative':'#fa8c94'}
    fig=go.Figure(go.Bar(x=list(counts.index),y=list(counts.values),marker_color=[colors.get(x,'#80bfff') for x in counts.index],
      text=list(counts.values),textposition='outside',textfont=dict(size=15,color='#f2f7ff'),
      hovertemplate='%{x}: %{y} headlines<extra></extra>'))
    fig.update_layout(showlegend=False,yaxis_title='Headlines',yaxis=dict(dtick=1),bargap=.49)
    return chart_theme(fig,285)

def live_bts_chart(observations):
    months=[d.strftime('%b %Y') for d,_ in observations]
    values=[v/1e6 for _,v in observations]
    fig=go.Figure(go.Scatter(x=months,y=values,mode='lines+markers',line=dict(color=CHART_CYAN,width=3),
          marker=dict(size=8,color='#b4effb'),fill='tozeroy',fillcolor='rgba(100,209,237,.10)',
          hovertemplate='%{x}<br>%{y:,.2f}M passengers<extra></extra>'))
    fig.update_layout(yaxis_title='Passengers (millions)',showlegend=False)
    return chart_theme(fig,310)

BTS_SOURCE='https://www.transtats.bts.gov/TRAFFIC/'
EU_SOURCE='https://ec.europa.eu/eurostat/en/web/products-eurostat-news/w/ddn-20261207-1'
BTS_API = 'https://data.bts.gov/resource/crem-w557.json'
BTS_DATASET = 'https://data.bts.gov/Research-and-Statistics/Monthly-Transportation-Statistics/crem-w557'
BTS_PASSENGERS = 'system_use_u_s_airline_2'
BTS_QUERY = {
    '$select': f'date,{BTS_PASSENGERS}',
    '$where': f'{BTS_PASSENGERS} is not null',
    '$order': 'date DESC',
    '$limit': 13,
}


def fetch_bts_traffic():
    response = requests.get(BTS_API, params=BTS_QUERY, timeout=12)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, list) or not payload:
        raise ValueError('BTS returned no monthly observations.')

    monthly = {}
    try:
        for row in payload:
            month = datetime.fromisoformat(row['date']).date()
            count = Decimal(str(row[BTS_PASSENGERS]))
            if (month.day != 1 or month in monthly or not count.is_finite()
                    or count <= 0 or count != count.to_integral_value()):
                raise ValueError('Invalid or duplicate BTS monthly observation.')
            monthly[month] = int(count)
    except (KeyError, TypeError, InvalidOperation) as exc:
        raise ValueError('Unexpected BTS response fields.') from exc
    return sorted(monthly.items()), datetime.now(timezone.utc)


def show_bts_traffic():
    st.markdown('<div class="section-tag">LIVE CONNECTOR / U.S. BTS</div>',unsafe_allow_html=True)
    st.subheader('Latest published monthly passengers')
    st.caption('Independent live-data panel: not controlled by the historical period selector. Monthly systemwide passenger enplanements on scheduled U.S. airline '
               'service, domestic and international, seasonally adjusted. '
               'The API serves published monthly statistics.')
    if st.button('Refresh BTS data', key='refresh_bts_traffic'):
        with st.spinner('Requesting monthly data from BTS…'):
            try:
                st.session_state['bts_observations'] = fetch_bts_traffic()
                st.session_state.pop('bts_error', None)
            except requests.HTTPError as exc:
                status = exc.response.status_code
                st.session_state['bts_error'] = f'BTS returned HTTP {status}.'
            except requests.RequestException:
                st.session_state['bts_error'] = 'The BTS request failed or timed out.'
            except ValueError:
                st.session_state['bts_error'] = 'BTS returned unusable monthly data.'

    saved = st.session_state.get('bts_observations')
    error = st.session_state.get('bts_error')
    if error:
        fallback = ('Showing the last successful API response from this session.' if saved
                    else 'The historical BTS comparison above remains available offline.')
        st.warning(f'{error} {fallback}')
    elif not saved:
        st.info('Select Refresh BTS data to retrieve the latest observations. '
                'The historical comparison is available above.')
    else:
        st.success('BTS API data loaded.')

    if saved:
        observations, fetched_at = saved
        latest_month, passengers = observations[-1]
        st.metric(latest_month.strftime('%B %Y') + ' · passenger enplanements',
                  f'{passengers:,}')
        st.caption(f'Last successful API retrieval: {fetched_at:%Y-%m-%d %H:%M:%S UTC}.')
        frame = pd.DataFrame(observations, columns=['Reporting month', 'Passenger enplanements'])
        frame['Reporting month'] = pd.to_datetime(frame['Reporting month']).dt.strftime('%Y-%m')
        st.plotly_chart(live_bts_chart(observations),use_container_width=True,key='bts_live_monthly_chart')
        with st.expander('Monthly passenger counts'):
            st.dataframe(frame.iloc[::-1], hide_index=True)
    st.markdown(f'[BTS Monthly Transportation Statistics]({BTS_DATASET})')

EU_API='https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/avia_paoc'
GNEWS_API='https://gnews.io/api/v4/search'

@st.cache_data(ttl=3600,show_spinner=False)
def get_json(url,params=None):
    r=requests.get(url,params=params,timeout=12,headers={'User-Agent':'AirIntel student research dashboard / Streamlit'})
    r.raise_for_status()
    return r.json()

st.markdown("""<div class="hero"><div class="eyebrow">AVIATION MARKET INTELLIGENCE  /  MBA MANAGERIAL ECONOMICS</div>
<h1>AirIntel<span style="color:#67d2eb">.</span></h1><p>Demand. Capacity. Performance. &nbsp; An economic intelligence platform linking aviation demand, capacity, cost assumptions and industry risk.</p></div>""",unsafe_allow_html=True)
st.markdown('<div class="insight"><b>THE MARKET QUESTION</b> &nbsp; When passenger demand and airline seat capacity move at different rates, what happens to utilization—and what should airline planners investigate next?</div>',unsafe_allow_html=True)

with st.sidebar:
    st.markdown('### ✈️ AirIntel Control Room')
    st.caption('U.S. airline intelligence · European context · aviation sentiment')
    st.caption('Select the U.S. reporting period within the U.S. market tab.')
    st.divider()
    st.markdown('**News API (optional)**')
    key=st.text_input('GNews API key',type='password',help='Get a free personal key at gnews.io. The key stays in this running session.')
    query=st.selectbox('News topic',['airline travel demand','airline fuel costs','airline flight delays'])
    st.caption('Free-tier news is delayed and limited to the last 30 days. No key? A clearly labeled educational text demonstration is available.')
    st.divider()
    st.caption('Data are NOT real time. U.S. and EU figures are separate geographies with different definitions.')

tab0,tab1,tab2,tab3,tab4,tab5,tab6,tab7=st.tabs(['🏠 Overview','📊 U.S. intelligence','🌍 Europe & APIs','🗞️ News signals','🧠 Economics lab','🎬 Briefing mode','📖 Glossary','📝 Speaker notes'])

# Source: BTS published June 2026 traffic table; total scheduled plus nonscheduled, system domestic/international.
# Published metrics include enplanements (000), revenue passenger miles (000), available seat miles (000), and load factor (%).
points={
 'June 2025': {'enplanements_k':89088,'rpm_k':105668759,'asm_k':124302583,'load_pct':85.00,'departures':834445},
 'June 2026': {'enplanements_k':87896,'rpm_k':105175642,'asm_k':123408721,'load_pct':85.22,'departures':829728},
 'Jul 2024–Jun 2025':{'enplanements_k':979908,'rpm_k':1134368581,'asm_k':1378704010,'load_pct':82.27,'departures':9387508},
 'Jul 2025–Jun 2026':{'enplanements_k':976009,'rpm_k':1145427722,'asm_k':1400521573,'load_pct':81.78,'departures':9475760}}

def pct(x,y):return (y/x-1)*100

def metric_delta(x,y,unit='%',absolute=False):
    if absolute:return f'{y-x:+.2f} pp'
    return f'{pct(x,y):+.2f}% YoY'

# ECONOMIC MODEL: user-adjustable, hypothetical, not an empirical estimate.
def implied_load_factor(base_load, demand_change_pct, capacity_change_pct):
    if capacity_change_pct <= -100:
        raise ValueError('Capacity must remain positive.')
    return base_load * (1 + demand_change_pct / 100) / (1 + capacity_change_pct / 100)


def breakeven_load_factor(yield_per_rpm, cost_per_asm):
    if yield_per_rpm <= 0:
        raise ValueError('Yield must be positive.')
    return 100 * cost_per_asm / yield_per_rpm


def scenario_profit_millions(load_factor_pct, yield_per_rpm, cost_per_asm, asm_millions=100):
    return asm_millions * ((load_factor_pct / 100) * yield_per_rpm - cost_per_asm)


def economic_story():
    j0, j1 = points['June 2025'], points['June 2026']
    y0, y1 = points['Jul 2024–Jun 2025'], points['Jul 2025–Jun 2026']
    return {
      'june_demand': pct(j0['rpm_k'], j1['rpm_k']),
      'june_capacity': pct(j0['asm_k'], j1['asm_k']),
      'june_load_pp': j1['load_pct'] - j0['load_pct'],
      'rolling_demand': pct(y0['rpm_k'], y1['rpm_k']),
      'rolling_capacity': pct(y0['asm_k'], y1['asm_k']),
      'rolling_load_pp': y1['load_pct'] - y0['load_pct'],
    }


def economic_comparison_chart():
    d = economic_story()
    fig = go.Figure()
    fig.add_trace(go.Bar(name='Demand · RPM change',x=['June year-on-year','Rolling 12 months'],
       y=[d['june_demand'],d['rolling_demand']],marker_color=CHART_CYAN))
    fig.add_trace(go.Bar(name='Capacity · ASM change',x=['June year-on-year','Rolling 12 months'],
       y=[d['june_capacity'],d['rolling_capacity']],marker_color=CHART_VIOLET))
    fig.update_layout(barmode='group',yaxis_title='Year-on-year change (%)',bargap=.36)
    return chart_theme(fig,335)


def render_capacity_simulator(prefix='lab'):
    st.caption('HYPOTHETICAL WHAT-IF MODEL · Uses the published rolling-year BTS load factor (81.78%) as a starting reference, not a forecast.')
    c1,c2 = st.columns(2)
    with c1:
        change_d=st.slider('Change in passenger-mile demand (RPM)',-20,20,5,1,key=prefix+'_demand',format='%d%%')
    with c2:
        change_c=st.slider('Change in available seat miles (ASM)',-20,20,3,1,key=prefix+'_capacity',format='%d%%')
    base=points['Jul 2025–Jun 2026']['load_pct']
    implied=implied_load_factor(base,change_d,change_c)
    a,b,c=st.columns(3)
    a.metric('Starting load factor',f'{base:.2f}%')
    b.metric('Implied utilization',f'{implied:.2f}%',f'{implied-base:+.2f} pp')
    c.metric('Demand − capacity growth',f'{change_d-change_c:+d} pp')
    if implied > 100:
        st.error('INFEASIBLE ASSUMPTION: implied demand exceeds available seat-miles. Capacity or demand assumptions must be revised.')
    elif implied < 0:
        st.error('The modeled utilization is invalid.')
    elif change_d>change_c:
        st.success('Demand grows faster than capacity. Other things equal, utilization rises. This may justify investigating capacity additions—but does not prove they are profitable.')
    elif change_d<change_c:
        st.warning('Capacity grows faster than demand. Utilization falls, increasing pressure to review schedules, network deployment, and unit costs.')
    else:
        st.info('Equal percentage changes in RPM and ASM leave load factor unchanged.')
    st.caption('Identity: New load factor = Starting load factor × (1 + ΔRPM) / (1 + ΔASM). This is arithmetic, not an estimated demand response.')


def render_break_even(prefix='lab'):
    st.caption('ASSUMPTION-BASED SIMULATION · Not actual airline fares, costs, profits, or an empirical forecast.')
    c1,c2=st.columns(2)
    with c1:
        yield_rpm=st.slider('Illustrative passenger yield (USD per RPM)',0.08,0.40,0.18,0.01,key=prefix+'_yield',format='$%.2f')
    with c2:
        casm=st.slider('Illustrative operating cost (USD per ASM)',0.06,0.30,0.14,0.01,key=prefix+'_casm',format='$%.2f')
    threshold=breakeven_load_factor(yield_rpm,casm)
    ref=points['Jul 2025–Jun 2026']['load_pct']
    margin=scenario_profit_millions(ref,yield_rpm,casm)
    a,b,c=st.columns(3)
    a.metric('Break-even load factor',f'{threshold:.1f}%')
    b.metric('BTS reference load factor',f'{ref:.2f}%')
    c.metric('Illustrative operating result',f'${margin:+.2f}M',help='Per 100 million available seat-miles, under the specified hypothetical yield and cost assumptions.')
    if threshold>100:
        st.error('Break-even exceeds 100% utilization: with these assumptions, fare yield or costs would need to change.')
    elif ref>=threshold:
        st.success('The reference load factor exceeds the modeled break-even threshold—but this is NOT evidence of actual airline profitability.')
    else:
        st.warning('The reference load factor is below the modeled break-even threshold under these assumptions.')
    st.latex(r'\text{Break-even LF}=\frac{\text{Cost per ASM}}{\text{Yield per RPM}}\times100')
    st.caption('Model: passenger revenue = RPM × assumed yield; operating cost = ASM × assumed CASM. The simplified model omits route mix, ancillary revenue, taxes, financing, and differences across carriers.')

with tab0:
    st.markdown('<div class="section-tag">00 / EXECUTIVE MARKET OVERVIEW</div>', unsafe_allow_html=True)
    st.header('Airline economics at a glance')
    st.write('**AirIntel** combines U.S. airline demand and capacity indicators, European passenger trends, aviation news sentiment and interactive economic scenarios to support evidence-based capacity planning.')
    st.markdown('<div class="insight"><b>THE CENTRAL QUESTION</b> &nbsp; When passenger demand and offered seat capacity change at different rates, what happens to utilization—and which capacity decisions deserve closer investigation?</div>', unsafe_allow_html=True)

    m1,m2,m3,m4 = st.columns(4)
    m1.metric('U.S. June 2026 load factor', '85.22%', '+0.22 pp YoY')
    m2.metric('U.S. rolling-year load factor', '81.78%', '−0.49 pp YoY')
    m3.metric('EU passengers · 2025', '1.09B', '+4.9% YoY')
    m4.metric('June 2026 U.S. RPM', '105.18B', '−0.47% YoY')
    st.caption('Source: published BTS June 2025–June 2026 and rolling-year T-100 snapshots; Eurostat 7 December 2026 release (rounded annual EU passengers). These values are published snapshots, not live API indicators. U.S. and EU definitions and periods differ.')

    st.markdown('#### The signal that matters')
    st.plotly_chart(economic_comparison_chart(), use_container_width=True, key='overview_growth_comparison')
    d=economic_story()
    st.markdown(f'<div class="insight"><b>MARKET FINDING</b> &nbsp; June year-on-year: RPM {d["june_demand"]:+.2f}%, ASM {d["june_capacity"]:+.2f}%, and load factor {d["june_load_pp"]:+.2f} percentage points. Across the rolling year, ASM grew faster than RPM, and load factor declined {abs(d["rolling_load_pp"]):.2f} percentage points. Reporting horizon changes the signal.</div>', unsafe_allow_html=True)

    st.markdown('#### How the intelligence becomes a decision')
    a,b,c = st.columns(3)
    with a:
        st.markdown('**01 · Observe the market**')
        st.write('BTS measures U.S. passenger-mile demand (RPM), supplied seat-miles (ASM) and load factors. Eurostat adds separate European passenger context.')
    with b:
        st.markdown('**02 · Monitor news signals**')
        st.write('GNews supplies recent headline and description text; VADER characterizes linguistic tone, not economic impact or profits.')
    with c:
        st.markdown('**03 · Investigate capacity**')
        st.write('Network planners can examine specific routes, aircraft size or flight frequency using incremental revenue, costs and competitive conditions.')
    st.info('**Who uses AirIntel?** Airline network and route planners, aviation market analysts, airport planners and students. Its evidence helps prioritize further analysis; it does not automatically prescribe route changes.')
    st.caption('Navigate to U.S. Intelligence and Europe & APIs for sources, News Signals for actual analyzed text, Economics Lab for hypothetical scenarios, Briefing Mode for the live presentation, and Glossary for definitions.')
    st.markdown(f'Official sources: [BTS traffic statistics]({BTS_SOURCE}) · [Eurostat annual release]({EU_SOURCE}) · [BTS live dataset]({BTS_DATASET})')

with tab1:
    st.markdown('<div class="section-tag">01 / U.S. MARKET INTELLIGENCE</div>',unsafe_allow_html=True)
    st.header('Demand, capacity & utilization')
    st.caption('Select the historical time horizon. The KPI cards and comparative chart below respond to your selection.')
    view=st.segmented_control('Choose a historical comparison',
        ['June 2025 vs June 2026','Rolling 12 months to June 2026'],
        default='June 2025 vs June 2026',key='historical_view')
    if view == 'Rolling 12 months to June 2026':
        earlier,later='Jul 2024–Jun 2025','Jul 2025–Jun 2026'
    else:
        earlier,later='June 2025','June 2026'
    a,b=points[earlier],points[later]
    st.markdown(f'<div class="source-strip"><b>HISTORICAL BTS COMPARISON</b> &nbsp; {earlier} → {later} &nbsp; · &nbsp; Published snapshot · Not the live API series</div>',unsafe_allow_html=True)
    st.markdown('#### Historical BTS comparison')
    st.caption(f'Comparison: {earlier} vs {later} | System total, scheduled and non-scheduled; domestic and international. Source: BTS T-100 traffic summary.')
    k1,k2,k3,k4=st.columns(4)
    k1.metric('Passenger enplanements',f'{b["enplanements_k"]/1000:,.2f} M',metric_delta(a['enplanements_k'],b['enplanements_k']))
    k2.metric('Revenue passenger miles',f'{b["rpm_k"]/1e6:,.2f} B',metric_delta(a['rpm_k'],b['rpm_k']))
    k3.metric('Available seat miles',f'{b["asm_k"]/1e6:,.2f} B',metric_delta(a['asm_k'],b['asm_k']))
    k4.metric('Passenger load factor',f'{b["load_pct"]:.2f}%',metric_delta(a['load_pct'],b['load_pct'],absolute=True))
    plot=pd.DataFrame({'Period':[earlier,later], 'Passenger miles (billions)':[a['rpm_k']/1e6,b['rpm_k']/1e6], 'Seat miles (billions)':[a['asm_k']/1e6,b['asm_k']/1e6]}).set_index('Period')
    st.plotly_chart(comparative_chart([earlier,later],[a['rpm_k']/1e6,b['rpm_k']/1e6],[a['asm_k']/1e6,b['asm_k']/1e6]),use_container_width=True,key='us_historical_comparison_chart')
    st.caption('Passenger miles (RPM) measure distance-weighted demand; available seat miles (ASM) measure distance-weighted capacity. Load factor = RPM / ASM × 100. Do not calculate load factor from passenger count / seat count across different flight distances.')
    c1,c2=st.columns([1,1])
    with c1:
        st.markdown('#### Economic interpretation')
        demand=pct(a['rpm_k'],b['rpm_k']); capacity=pct(a['asm_k'],b['asm_k'])
        if demand>capacity:
            st.success(f'Distance-weighted passenger demand changed **{demand:+.2f}%**, faster than seat capacity **{capacity:+.2f}%**. Utilization consequently moved upward.')
        else:
            st.warning(f'Distance-weighted passenger demand changed **{demand:+.2f}%**, while available seat capacity changed **{capacity:+.2f}%**. Utilization consequently moved downward.')
        st.write('**Decision:** An airline planner could investigate whether capacity should be reduced, redeployed or expanded on specific routes. Aggregate totals are not sufficient to choose a route or prove profitability.')
    with c2:
        st.markdown('#### Source and traceability')
        st.write(f'**Source:** U.S. Bureau of Transportation Statistics (BTS), T-100 Air Carrier Traffic Statistics. **Reference period:** {later}.')
        st.markdown(f'[View the official published figures]({BTS_SOURCE})')
        st.dataframe(pd.DataFrame([{'Period':name,**p} for name,p in [(earlier,a),(later,b)]]).rename(columns={'enplanements_k':'Enplanements (000)','rpm_k':'RPM (000)','asm_k':'ASM (000)','load_pct':'Load factor (%)','departures':'Revenue departures'}),hide_index=True,use_container_width=True)
    st.caption('Historical values are published BTS data embedded in the app; the selector changes ONLY these cards and charts.')
    st.markdown('#### Why the time horizon matters')
    st.plotly_chart(economic_comparison_chart(),use_container_width=True,key='us_economic_growth')
    story=economic_story()
    st.markdown(f"""<div class="insight"><b>ECONOMIC INTERPRETATION</b> &nbsp; June: RPM {story['june_demand']:+.2f}% versus ASM {story['june_capacity']:+.2f}%, with load factor {story['june_load_pp']:+.2f} pp. Rolling 12 months: RPM {story['rolling_demand']:+.2f}% versus ASM {story['rolling_capacity']:+.2f}%, with load factor {story['rolling_load_pp']:+.2f} pp. One month of tighter capacity did not erase the broader utilization pressure.</div>""",unsafe_allow_html=True)
    st.caption('Economic concepts: short-run capacity rigidity; perishable seats; utilization of capital-intensive assets. These aggregate data do not identify ticket-price changes, costs, profits or route-level competition.')

    st.divider()
    with st.expander('🔄 LIVE BTS API · Latest monthly passenger series (separate from historical comparison)',expanded=False):
        show_bts_traffic()

with tab2:
    st.markdown('<div class="section-tag">02 / EUROPEAN AVIATION</div>',unsafe_allow_html=True)
    st.header('Europe · Passenger market pulse')
    c1,c2,c3=st.columns(3)
    c1.metric('EU air passengers in 2025','1.09 billion')
    c2.metric('EU passenger growth, 2025','+4.9%')
    c3.metric('EU air passengers in 2024','1.04 billion')
    st.caption(f'Source: Eurostat news release, 7 December 2026, based on official air transport statistics (`avia_paoc`). [Official release]({EU_SOURCE}). Rounded annual totals.')
    st.plotly_chart(eu_chart(),use_container_width=True,key='europe_main_chart')
    st.write('**Interpretation:** European passenger activity increased in 2025. This supports the relevance of travel-demand monitoring, but does not mean every airline grew or every route was profitable.')
    st.divider()
    st.subheader('Inspect the Eurostat API')
    st.write('The core findings above are sourced and available offline. These controls demonstrate direct API retrieval, but they may fail if endpoints change or the classroom network blocks access.')
    if st.button('Try Eurostat API',use_container_width=True):
        try:
            result=get_json(EU_API,{'geo':'EU27_2020','freq':'A','sinceTimePeriod':'2024'})
            st.success('Eurostat API returned data and dimension metadata.')
            st.json({'id':result.get('id'), 'size':result.get('size'), 'label':result.get('label'), 'sample_values':list(result.get('value',{}).items())[:6]})
            st.caption(f'API endpoint: {EU_API} · filtered JSON-stat response')
        except Exception as exc:st.error(f'Eurostat API request unsuccessful: {exc}')
    st.markdown('**Three proposed platforms:** BTS (U.S. numerical), Eurostat (European numerical), GNews (recent textual news).')

sample_texts=[
 {'title':'Airline demand improves as leisure travel increases','description':'Fictional classroom example about stronger travel demand.'},
 {'title':'Fuel costs pressure airline profitability','description':'Fictional classroom example about rising jet fuel expenses.'},
 {'title':'Airlines announce their annual scheduling updates','description':'Fictional classroom example with relatively neutral language.'}]

with tab3:
    st.markdown('<div class="section-tag">03 / AVIATION NEWS MONITOR</div>',unsafe_allow_html=True)
    st.header('Industry narrative & sentiment')
    st.write('VADER analyzes **headline and description language**, not future share returns, aviation safety, or actual airline profitability.')
    use_live=st.toggle('Fetch fresh news with GNews (requires API key)',value=False,key='gnews_enabled')
    if use_live and not key:
        st.warning('Enter a GNews key in the sidebar. Until then, labeled fictional text examples are shown.')
    articles=sample_texts
    tag='FICTIONAL EDUCATIONAL TEXT — not current news'
    if use_live and key:
        try:
            payload=get_json(GNEWS_API,{'q':query,'lang':'en','max':10,'apikey':key})
            news=payload.get('articles',[])
            if news:
                articles=[{'title':x.get('title',''),'description':x.get('description') or '', 'url':x.get('url',''), 'publishedAt':x.get('publishedAt',''), 'source':(x.get('source') or {}).get('name','')} for x in news]
                tag='LIVE GNEWS API RESPONSE — recent headlines (publication delay applies)'
            else:st.warning('No articles returned. Showing clearly labeled fictional examples.')
        except Exception as exc:
            st.error(f'GNews unavailable: {exc}. Showing clearly labeled fictional examples.')
    if tag.startswith("FICTIONAL"):
        st.warning(tag)
    else:
        st.success(tag)
    analyzer=SentimentIntensityAnalyzer()
    scored=[]
    for art in articles:
        composite=(art.get('title') or '')+'. '+(art.get('description') or '')
        score=analyzer.polarity_scores(composite)['compound']
        label='Positive' if score>=0.05 else 'Negative' if score<=-0.05 else 'Neutral'
        scored.append({'Headline':art['title'],'Text analyzed':composite,'VADER score':round(score,3),'Class':label,'Published':art.get('publishedAt',''), 'Source':art.get('source',''), 'URL':art.get('url','')})
    frame=pd.DataFrame(scored)
    counts=frame['Class'].value_counts().reindex(['Positive','Neutral','Negative'],fill_value=0)
    c1,c2=st.columns([1,2])
    with c1:
        st.metric('Headlines analyzed',len(frame))
        st.metric('Average VADER compound',f'{frame["VADER score"].mean():+.3f}')
        st.plotly_chart(sentiment_chart(counts),use_container_width=True,key='news_sentiment_distribution_chart')
    with c2:
        st.dataframe(frame,use_container_width=True,hide_index=True)
    st.caption('VADER compound score ∈ [-1, 1]. Thresholds: positive ≥ 0.05; negative ≤ -0.05; otherwise neutral. These are heuristic linguistic categories, not predictive probabilities.')
    if tag.startswith('LIVE'):
        st.caption('Text source: GNews API; see headline source names, URLs and publication times in the table. Free plan may be delayed by 12 hours and limited to 30 days.')

with tab4:
    st.markdown('<div class="section-tag">04 / APPLIED MANAGERIAL ECONOMICS</div>',unsafe_allow_html=True)
    st.header('The airline economics decision lab')
    st.markdown('<div class="insight"><b>THE MANAGERIAL QUESTION</b> &nbsp; When passenger demand and available capacity grow at different rates, is a change in flight frequency, aircraft gauge or network allocation worth investigating?</div>',unsafe_allow_html=True)
    st.subheader('Evidence · short run versus rolling year')
    st.plotly_chart(economic_comparison_chart(),use_container_width=True,key='lab_growth')
    story=economic_story()
    a,b=st.columns(2)
    with a:
        st.metric('June load-factor change',f"{story['june_load_pp']:+.2f} pp")
        st.caption('BTS June 2025 → June 2026 · June capacity contracted faster than RPM demand.')
    with b:
        st.metric('Rolling-year load-factor change',f"{story['rolling_load_pp']:+.2f} pp")
        st.caption('BTS July–June annual comparisons · capacity expanded faster than RPM demand.')
    st.caption(f'Source: [BTS published traffic statistics]({BTS_SOURCE}) · Historical snapshots in the app; do not confuse with the live monthly passenger API.')
    st.divider()
    st.subheader('Simulation A · Demand vs. supply capacity')
    render_capacity_simulator('lab')
    st.divider()
    st.subheader('Simulation B · Break-even operating economics')
    render_break_even('lab')
    st.divider()
    st.subheader('Competition, shocks and managerial strategy')
    x,y,z=st.columns(3)
    with x:
        st.markdown('**Oligopoly & differentiation**')
        st.write('Airlines compete on fares, schedules, network coverage, loyalty programs and service. A high national load factor does not establish market power on any specific route.')
    with y:
        st.markdown('**Cost structure & marginal decisions**')
        st.write('Fleet, crew and slots involve costly capacity commitments. When a flight has empty seats, serving an additional passenger may have lower incremental cost than adding a new flight.')
    with z:
        st.markdown('**Uncertainty & shocks**')
        st.write('Fuel-price movements, airport disruptions, regulation and demand surprises can change optimal capacity. News sentiment provides context, not a forecast.')
    st.info('**Decision rule:** Investigate additional capacity when expected *incremental* contribution exceeds incremental operating cost, subject to aircraft, crew, slots and competitive responses. The dashboard is a screening tool—not a route-level optimizer.')

with tab5:
    st.markdown('<div class="section-tag">05 / AUDIENCE EXPERIENCE</div>',unsafe_allow_html=True)
    st.header('AirIntel · Market intelligence briefing')
    st.caption('Audience-facing · 7 sections · approximately 12–15 minutes · select Next to advance')
    sections=['01 · The economic problem','02 · Sources and API evidence','03 · Demand versus capacity','04 · European market context','05 · News sentiment and risk','06 · Utilization simulation','07 · Break-even and decision']
    if 'presentation_step' not in st.session_state:
        st.session_state.presentation_step=0
    step=st.session_state.presentation_step
    left,right=st.columns([5,1])
    with left:st.progress((step+1)/len(sections),text=f'Section {step+1} of {len(sections)}')
    with right:st.caption('~15-minute walkthrough')
    st.markdown(f'<div class="presentation-kicker">{sections[step]}</div>',unsafe_allow_html=True)
    st.markdown('---')
    if step==0:
        st.markdown('<div class="hero"><div class="eyebrow">AIRINTEL / THE BUSINESS QUESTION</div><h1>Demand × Capacity × Utilization</h1><p>How can airlines respond when passenger demand and seat capacity change at different rates?</p></div>',unsafe_allow_html=True)
        st.markdown('<div class="presentation-sub">The economic trade-off: capacity is costly to supply, while unused seats expire the moment a flight departs.</div>',unsafe_allow_html=True)
        st.write('Capacity planning determines how many seat-miles an airline offers before uncertain passenger demand materializes. Excess supply can depress utilization; insufficient supply may forgo profitable sales.')
        st.info('Economic problem: match distance-weighted passenger demand (RPM) with supplied seat capacity (ASM), while managing cost, risk and route competition.')
    elif step==1:
        st.title('Three data sources, one decision framework')
        st.table(pd.DataFrame([
          ['BTS (United States)','Passenger miles, seat miles and load factors','Published BTS T-100 statistics; optional live monthly passenger API'],
          ['Eurostat (Europe)','EU annual passenger trends','Official publication; live JSON-stat API example'],
          ['GNews','Current aviation headlines and descriptions','API + VADER sentiment scores']],columns=['Platform','Indicator','Method']))
        st.info('An API lets software request structured data from an external service. The U.S. KPI comparison is a published snapshot; the live BTS refresh is a separate series.')
    elif step==2:
        st.title('U.S. demand and airline capacity')
        june1,june2=points['June 2025'],points['June 2026']
        cc=st.columns(3)
        cc[0].metric('June 2026 RPM',f"{june2['rpm_k']/1e6:.2f} billion",f"{pct(june1['rpm_k'],june2['rpm_k']):+.2f}% YoY")
        cc[1].metric('June 2026 ASM',f"{june2['asm_k']/1e6:.2f} billion",f"{pct(june1['asm_k'],june2['asm_k']):+.2f}% YoY")
        cc[2].metric('June 2026 load factor',f"{june2['load_pct']:.2f}%",f"{june2['load_pct']-june1['load_pct']:+.2f} pp")
        st.plotly_chart(comparative_chart(['June 2025','June 2026'],[june1['rpm_k']/1e6,june2['rpm_k']/1e6],[june1['asm_k']/1e6,june2['asm_k']/1e6]),use_container_width=True,key='briefing_june_comparison_chart')
        st.caption('BTS T-100 published June traffic snapshot. RPM: distance-weighted demand. ASM: distance-weighted seat capacity. Load factor = RPM / ASM.')
        st.info('June: capacity fell faster than passenger miles, raising utilization slightly. This demonstrates a supply-adjustment mechanism, not a conclusion about prices or airline profits.')
    elif step==3:
        st.title('European passenger demand')
        cc=st.columns(3)
        cc[0].metric('2024 EU air passengers','1.04 billion')
        cc[1].metric('2025 EU air passengers','1.09 billion')
        cc[2].metric('Annual change','+4.9%')
        st.plotly_chart(eu_chart(),use_container_width=True,key='briefing_eu')
        st.caption('Source: Eurostat December 7, 2026 release; rounded full-year totals. Different time period and geography from the U.S. June data.')
        st.write('European passenger demand expanded in 2025, but aggregate growth does not demonstrate that every airline or route was profitable.')
    elif step==4:
        st.title('Headlines become sentiment signals')
        st.write('GNews retrieves article headlines and descriptions. VADER scores the language from −1 (negative) to +1 (positive), then assigns a category.')
        if tag.startswith('LIVE'):
            cc=st.columns(3)
            cc[0].metric('Real headlines analyzed',len(frame))
            cc[1].metric('Mean compound score',f"{frame['VADER score'].mean():+.3f}")
            cc[2].metric('Positive headlines',int(counts.get('Positive',0)))
            st.plotly_chart(sentiment_chart(counts),use_container_width=True,key='briefing_news_sentiment_chart')
            st.dataframe(frame[['Headline','VADER score','Class','Source']],hide_index=True,use_container_width=True)
            st.success('Real GNews headline/description sample; news publication delay applies.')
        else:
            st.warning('Live GNews is not enabled. Open Sentiment, enter your key privately and enable the toggle; otherwise the following is only a demonstration.')
            st.dataframe(frame[['Headline','VADER score','Class']],hide_index=True,use_container_width=True)
        st.caption('This describes the tone of a small article sample, not profitability or forecasts.')
    elif step==5:
        st.title('Managerial economics · what the data imply')
        st.plotly_chart(economic_comparison_chart(),use_container_width=True,key='briefing_growth')
        d=economic_story()
        c=st.columns(2)
        c[0].metric('June load-factor change',f"{d['june_load_pp']:+.2f} pp")
        c[1].metric('Rolling-year change',f"{d['rolling_load_pp']:+.2f} pp")
        st.markdown('**Interpretation:** In June, shrinking supply capacity slightly outpaced shrinking passenger-mile demand. Over the year, capacity expansion outpaced demand growth. The reporting horizon changes the managerial question.')
        st.markdown('**Try the what-if model:** Move demand and capacity independently to see the arithmetic effect on utilization.')
        render_capacity_simulator('briefing')
        st.caption(f'BTS historical snapshots. Demand and capacity changes in the slider are hypothetical, not measured predictions. [Official source]({BTS_SOURCE}).')
    else:
        st.title('From load factors to profitable capacity choices')
        st.markdown('**Break-even operating logic** · A full aircraft is not necessarily profitable, and a partially filled aircraft can sometimes cover its costs. The answer depends on fares, distance, costs and revenue mix.')
        render_break_even('briefing')
        st.markdown('**Strategic conclusion:** A network planning team should compare *incremental contribution* from a proposed flight or aircraft change with its incremental cost, then examine route-specific demand, airport constraints and competitor response.')
        st.markdown('<div class="insight"><b>THE DECISION</b> &nbsp; Investigate reallocating capacity where demand and supply diverge. Do not cut or add routes based on national averages alone.</div>',unsafe_allow_html=True)
        st.caption('Limitations: BTS reporting lags; separate U.S./EU geographies; GNews is a small, nonrepresentative sample; yield and cost sliders are assumptions. All observed metrics are labeled by source and period.')
    st.markdown('---')
    previous,next_col=st.columns(2)
    with previous:
        if st.button('← Previous',disabled=step==0,use_container_width=True,key='pres_prev'):
            st.session_state.presentation_step-=1
            st.rerun()
    with next_col:
        if st.button('Next →' if step<6 else '↻ Restart presentation',use_container_width=True,key='pres_next'):
            st.session_state.presentation_step=(step+1)%7
            st.rerun()

GLOSSARY_GROUPS = {
    'Aviation & market indicators': [
        ('RPM · Revenue Passenger Miles', 'Paying passengers multiplied by the distance they fly. A distance-weighted measure of airline passenger demand.'),
        ('ASM · Available Seat Miles', 'Seats offered multiplied by the distance flown. A distance-weighted measure of supplied airline capacity.'),
        ('Passenger load factor (LF)', 'RPM ÷ ASM × 100. The proportion of available seat-mile capacity occupied by paying passenger traffic.'),
        ('Enplanements', 'Passenger boardings. This counts people boarding flights, rather than the distance they travel.'),
        ('Year-on-year (YoY)', 'Compares a period with the corresponding period one year earlier.'),
        ('Rolling 12 months', 'A consecutive 12-month window, used here to compare July–June annual periods.'),
        ('Percentage points (pp)', 'The arithmetic difference between two percentages, for example 80% to 82% = +2 pp.'),
    ],
    'Managerial economics & decisions': [
        ('Capacity utilization', 'How intensively available supply is used. In this dashboard it is measured by the passenger load factor.'),
        ('Passenger yield', 'Passenger revenue per revenue passenger mile (USD/RPM). Used only as an assumed slider input in the economic simulation.'),
        ('CASM · Cost per Available Seat Mile', 'Operating expense divided by ASM (USD/ASM). An assumed slider input in the economic simulation.'),
        ('Break-even load factor', 'In the simplified simulation: (CASM ÷ passenger yield) × 100. The load factor at which modeled passenger revenue equals modeled operating expense.'),
        ('Incremental revenue and cost', 'Additional revenue and additional cost associated with a specific proposed change, such as one more flight.'),
        ('Oligopoly', 'A market in which relatively few major firms compete, potentially with product or service differentiation.'),
        ('Perishable capacity', 'An unsold airline seat cannot be sold after its flight has departed.'),
    ],
    'APIs & data reliability': [
        ('API · Application Programming Interface', 'A defined way for an application to request data from an external service.'),
        ('BTS', 'The U.S. Bureau of Transportation Statistics, a source of airline traffic and capacity observations.'),
        ('Eurostat', 'The statistical office of the European Union, providing official European statistics.'),
        ('GNews', 'An API service supplying recent news article titles, descriptions and publisher metadata.'),
        ('JSON', 'A structured, machine-readable data format commonly returned by APIs.'),
        ('Cached response', 'A previous API result saved temporarily for reuse instead of being fetched on each rerun.'),
        ('Published snapshot', 'Fixed, sourced values embedded in the dashboard, not automatically refreshed from a live API.'),
    ],
    'News sentiment & methodology': [
        ('VADER', 'Valence Aware Dictionary and sEntiment Reasoner, a rule-based tool for identifying the linguistic tone of English text.'),
        ('Compound sentiment score', 'The normalized overall VADER score for analyzed text, ranging from −1 (negative) to +1 (positive).'),
        ('Positive classification', 'A compound VADER score of +0.05 or greater.'),
        ('Neutral classification', 'A compound VADER score strictly between −0.05 and +0.05.'),
        ('Negative classification', 'A compound VADER score of −0.05 or less.'),
        ('Text analyzed', 'For AirIntel, the combined news headline and description retrieved from GNews.'),
        ('Sample limitation', 'A small keyword-selected news sample is not representative of all airlines and cannot establish industry profits or forecast demand.'),
    ],
}

with tab6:
    st.markdown('<div class="section-tag">06 / REFERENCE & METHODOLOGY</div>', unsafe_allow_html=True)
    st.header('Glossary & methodology')
    st.write('A searchable guide to the metrics, economic concepts, data sources and sentiment-analysis method used throughout AirIntel.')
    qcol,ccol = st.columns([2,1])
    with qcol:
        glossary_search = st.text_input('Search definitions', placeholder='Try RPM, break-even or VADER', key='airintel_glossary_search')
    with ccol:
        glossary_category = st.selectbox('Filter by topic', ['All topics', *GLOSSARY_GROUPS.keys()], key='airintel_glossary_category')
    search_term = glossary_search.strip().casefold()
    matched = 0
    for group, entries in GLOSSARY_GROUPS.items():
        if glossary_category != 'All topics' and glossary_category != group:
            continue
        selected = [(term,definition) for term,definition in entries if search_term in (term+' '+definition).casefold()]
        if not selected:
            continue
        matched += len(selected)
        with st.expander(f'{group} · {len(selected)} terms', expanded=bool(search_term) or glossary_category == group):
            for term, definition in selected:
                st.markdown(f'**{term}**')
                st.write(definition)
                st.divider()
    if not matched:
        st.info('No definitions match your search. Try a broader term.')
    st.caption(f'{matched} matching definitions · Reference content; it does not make API requests.')
    st.markdown('#### Key calculations')
    st.latex(r'\text{Load factor (\%)} = \frac{\text{RPM}}{\text{ASM}} \times 100')
    st.latex(r'\text{Modeled new LF} = \text{Starting LF} \times \frac{1+\Delta\text{RPM}}{1+\Delta\text{ASM}}')
    st.latex(r'\text{Modeled break-even LF (\%)} = \frac{\text{CASM}}{\text{Passenger yield}} \times 100')
    st.caption('The two scenario formulas describe hypothetical arithmetic relationships, not measured causal effects or forecasts. All assumed fares/costs in Economics Lab are illustrative.')
    st.markdown('#### Source and interpretation boundaries')
    st.write('**BTS:** Published U.S. historical T-100 values in the main comparison; a separate live API panel retrieves seasonally adjusted monthly scheduled passenger boardings.')
    st.write('**Eurostat:** Published EU annual passenger figures are embedded in the cards; the live API inspector separately demonstrates structured retrieval.')
    st.write('**GNews / VADER:** Live article text can be scored for positive, neutral or negative wording. News tone does **not** measure industry profitability, and the small sample is not representative.')

with tab7:
    st.subheader('Private speaker guide · do not project this tab')
    st.markdown("""
**15-minute briefing plan (approximate; keep this tab private)**

1. **Economic problem (1.5 min):** An airline seat becomes unsellable when the plane departs. Demand is uncertain, but much capacity is committed in advance. Introduce the question: what happens when RPM demand and ASM capacity grow at different rates?
2. **Data & APIs (1.5 min):** API = software interface that retrieves structured data. BTS supplies U.S. aviation observations (historical published snapshots plus a separate live monthly enplanement API); Eurostat supplies EU passenger figures and a JSON-stat API; GNews supplies recent article titles and descriptions. Demonstrate *one* live API if the connection is reliable.
3. **U.S. evidence (3 min):** June 2026 vs June 2025: RPM −0.47%, ASM −0.72%, LF +0.22 pp. Compare to the rolling year: RPM +0.97%, ASM +1.58%, LF −0.49 pp. Explain why both views matter. BTS published data, not route-level economics.
4. **EU context (1.5 min):** 2025 passengers about 1.09B vs 1.04B in 2024; +4.9%, rounded. Different region and reporting period; no direct claim of relative industry performance.
5. **News sentiment (2 min):** Turn on GNews and enter the API key privately; show real article text and source, VADER compound (-1 to +1) and three classes. The example number of headlines and average can change. Global headline tone is not U.S. airline profitability or a causal driver.
6. **Economic reasoning & utilization model (3 min):** Show June vs rolling growth comparison and change both what-if sliders. Explain utilization identity and high fixed costs/short-run capacity adjustment. If simulated utilization exceeds 100%, explain why the scenario is infeasible.
7. **Break-even/decision (2.5 min):** Show how cost per ASM and yield per RPM determine an assumed break-even LF; stress these sliders are hypothetical. Recommend investigating incremental route-level contribution, fuel, crew, fees, fare yield, competition and network constraints before adjusting capacity.

**If an API times out:** Show last successful BTS response if available, use published BTS snapshots; demonstrate Eurostat JSON or GNews if working. Never claim stale/cached numbers are real-time.

**Three questions to anticipate:** Why RPM instead of just passengers? Different flight lengths matter. Does high LF guarantee profit? No, yield and cost determine financial performance. Can VADER predict prices? No, it scores linguistic tone and misses some context.
""")
    st.divider()
    st.subheader('Professor rubric — on-screen evidence')
    st.dataframe(pd.DataFrame([
      ('Operational dashboard and clarity','U.S., Europe, news, Economics Lab and briefing tabs'),
      ('Indicators with units and source','BTS published snapshot; EU source and periods; news sources'),
      ('Relevant market question','Demand RPM versus capacity ASM and LF'),
      ('API retrieval example','BTS monthly refresh, Eurostat inspection, or GNews headlines'),
      ('Sentiment score and exact text','News tab: scored headline + description, source, timestamps'),
      ('Specific finding','June vs rolling load-factor directions and growth rates'),
      ('Who uses it and why','Network planners: investigate route-level incremental contribution')
    ],columns=['Rubric criterion','Evidence']),hide_index=True,use_container_width=True)
