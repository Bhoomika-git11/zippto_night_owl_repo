import re, duckdb, streamlit as st

METRICS = {'margin': ('round(avg(cm),2)', 'margin_per_order'), 'refund': ('round(100*sum(refund)/sum(gmv),2)', 'refund_rate_pct'),
    'on time': ('round(100*avg(on_time::INT),2)', 'on_time_pct'), 'aov': ('round(avg(gmv),2)', 'aov'),
    'average order value': ('round(avg(gmv),2)', 'aov'), 'net gmv': ('round(sum(gmv-refund),2)', 'net_gmv'),
    'gmv': ('round(sum(gmv),2)', 'gmv'), 'orders': ('count(*)', 'orders')}
GROUPS = {'city': 'city', 'week': 'week', 'store': 'store_id', 'group': 'grp', 'hour': 'hr'}
CITIES = ['bengaluru', 'mumbai', 'gurugram', 'hyderabad']
FILLER = set('what is the how many much of by per in for since launch show me and vs each rate value average '
             'contribution order orders night day experiment percentage'.split())

def to_sql(question):
    q = ' '.join(re.findall(r'[a-z]+', question.lower().replace('-', ' ')))
    metric = next((k for k in METRICS if re.search(rf'\b{k}\b', q)), None)
    rest = re.sub(rf'\b{metric}\b', '', q).split() if metric else []
    if not metric or any(w not in FILLER and w not in GROUPS and w not in CITIES for w in rest):
        return None
    where = ['since_launch']
    night, day = re.search(r'\bnight\b', q), re.search(r'\bday\b', q)
    if night and not day: where.append('is_night')
    if day and not night: where.append('NOT is_night')
    cities = [c.title() for c in CITIES if c in q.split()]
    if cities: where.append('city IN (' + ', '.join(f"'{c}'" for c in cities) + ')')
    cols = [GROUPS[w] for w in GROUPS if re.search(rf'\b{w}\b', q)]
    if night and day: cols.append('is_night')
    if len(cities) > 1 and 'city' not in cols: cols.append('city')
    expr, name = METRICS[metric]
    keys = ', '.join(cols)
    sql = f"SELECT {keys + ', ' if cols else ''}{expr} AS {name}\nFROM orders WHERE {' AND '.join(where)}"
    order = keys if {'week', 'hr'} & set(cols) else name + ('' if metric == 'margin' else ' DESC')
    return sql + (f'\nGROUP BY {keys} ORDER BY {order}' if cols else '')

@st.cache_resource
def db():
    con = duckdb.connect()
    con.execute("CREATE TABLE orders AS SELECT * FROM 'data/orders_clean.parquet'")
    return con

st.title('Ask the data')
st.caption('Free keyword-based question box (no AI model). All answers cover the period since launch. '
           'Metrics: orders, GMV, net GMV, AOV, margin, on-time, refund rate. Break down by city, week, store, group or hour.')
question = st.text_input('Question', placeholder='Night margin per order by city', max_chars=200)
if question:
    sql = to_sql(question)
    if sql:
        st.dataframe(db().cursor().execute(sql).df(), hide_index=True)
        st.code(sql, language='sql')
    else:
        st.info('I could not understand that. Try: "night margin per order by city" or "how many night orders".')
