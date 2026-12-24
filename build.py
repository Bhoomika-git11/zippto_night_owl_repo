"""Clean the raw data, answer the 12 questions, export the dashboard file. Usage: python build.py"""
import duckdb, re
con = duckdb.connect()
con.execute(open('sql/01_clean.sql').read())
out = []
for block in re.split(r'(?m)^-- (?=Q\d)', open('sql/02_questions.sql').read())[1:]:
    q, sql = block.split('\n', 1)
    out.append(f"== {q}\n{con.execute(sql).df().to_string(index=False)}")
print('\n'.join(out))
con.execute("COPY (SELECT * EXCLUDE(promo_code, ts_ist) FROM orders) TO 'data/orders_clean.parquet' (FORMAT parquet, COMPRESSION zstd)")
con.execute("COPY empty_store_nights TO 'data/empty_store_nights.parquet' (FORMAT parquet)")
