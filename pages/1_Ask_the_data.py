import duckdb, anthropic, streamlit as st

MODEL = 'claude-haiku-5-5'
SCHEMA = """DuckDB table orders: one row per cleaned, delivered order. Columns: order_id, customer_id, store_id, city
(Bengaluru, Mumbai, Gurugram, Hyderabad), order_date, hr (IST), is_night (hr<4), since_launch (from 2026-09-28),
week (1-16, launch is week 9), gmv, discount, delivery_fee, promised_minutes, delivered_minutes, on_time, refund,
grp (free_delivery, control), net_revenue, rider_cost, packaging, store_cost, cm (contribution margin in rupees).
Net GMV = gmv - refund. Unless the user says otherwise, use since_launch."""

st.title('Ask the data')
st.caption('Answers come from AI-written SQL. Check the query before relying on a number.')

@st.cache_resource
def db():
    con = duckdb.connect()
    con.execute("CREATE TABLE orders AS SELECT * FROM 'data/orders_clean.parquet'")
    con.execute("SET enable_external_access=false")
    con.execute("SET lock_configuration=true")
    return con

question = st.text_input('Question', placeholder='Night margin per order by city since launch?', max_chars=300)
if st.button('Ask') and question:
    st.session_state.asked = st.session_state.get('asked', 0) + 1
    if st.session_state.asked > 10:
        st.warning('Limit of 10 questions per session reached.'); st.stop()
    sql = ''
    try:
        reply = anthropic.Anthropic(api_key=st.secrets['ANTHROPIC_API_KEY']).messages.create(
            model=MODEL, max_tokens=2000,
            system=SCHEMA + '\nReply with one DuckDB SELECT statement only, no markdown.',
            messages=[{'role': 'user', 'content': question}])
        sql = ''.join(b.text for b in reply.content if b.type == 'text').strip()
        sql = sql.removeprefix('```sql').strip('`').strip()
        cur = db().cursor()
        parts = cur.extract_statements(sql)
        if len(parts) != 1 or parts[0].type != duckdb.StatementType.SELECT:
            raise ValueError('Only a single SELECT is allowed.')
        st.dataframe(cur.execute(sql).df().head(500), hide_index=True)
    except Exception as e:
        st.error(f'Could not answer: {type(e).__name__}. Check the API key or rephrase.')
    if sql:
        st.code(sql, language='sql')
