import pandas as pd, plotly.express as px, streamlit as st
st.set_page_config(page_title='Zippto Night Owl', layout='wide')

@st.cache_data
def load():
    o = pd.read_parquet('data/orders_clean.parquet')
    o['band'] = pd.cut(o.hr, [-1,3,5,11,16,21,23], labels=['00-04 night','04-06','06-12','12-17','17-22','22-24']).astype(str)
    return o
o = load()
st.title('Zippto Night Owl')
st.caption('Cleaned, delivered orders. IST. Launch = 28 Sep 2026 (week 9). Margin includes night store cost.')
d = o
for col, label in [('city','City'),('band','Hour band'),('week','Week'),('grp','Experiment group')]:
    pick = st.sidebar.multiselect(label, sorted(o[col].unique()), placeholder='All')
    if pick: d = d[d[col].isin(pick)]
if st.sidebar.checkbox('Since launch only', True): d = d[d.since_launch]
if d.empty: st.warning('No orders match these filters. Weeks 1-8 are before launch: untick "Since launch only" to see them.'); st.stop()

def summary(x, by):
    g = x.groupby(by).agg(orders=('gmv','size'), gmv=('gmv','sum'), aov=('gmv','mean'), margin_per_order=('cm','mean'), on_time=('on_time','mean'))
    per = x.groupby([by,'customer_id']).size()
    g['repeat_rate'] = (per >= 2).groupby(level=0).mean()*100
    g['on_time'] *= 100
    return g.reset_index()

n = d.groupby('customer_id').size()
vals = [('Orders', f'{len(d):,}'), ('GMV', f'₹{d.gmv.sum()/1e7:.2f} cr'), ('AOV', f'₹{d.gmv.mean():.0f}'),
        ('Margin / order', f'₹{d.cm.mean():.2f}'), ('Repeat rate', f'{(n>=2).mean():.1%}'), ('On-time', f'{d.on_time.mean():.1%}')]
for c,(k,v) in zip(st.columns(6), vals): c.metric(k, v)

metric = st.selectbox('Chart metric', ['margin_per_order','orders','gmv','aov','repeat_rate','on_time'])
a, b = st.columns(2)
a.plotly_chart(px.line(summary(d,'week'), x='week', y=metric, title='By week', markers=True))
b.plotly_chart(px.bar(summary(d,'band'), x='band', y=metric, title='By hour band').update_xaxes(type='category'))
st.subheader('Drill-down: city → store → day')
st.dataframe(summary(d,'city').round(2), hide_index=True)
city = st.selectbox('City', sorted(d.city.unique()))
dc = d[d.city==city]
st.dataframe(summary(dc,'store_id').round(2), hide_index=True)
store = st.selectbox('Store', sorted(dc.store_id.unique()))
st.dataframe(summary(dc[dc.store_id==store],'order_date').round(2), hide_index=True)
