"""Independent pandas re-implementation of headline numbers, plus the fee-scenario used in the memo."""
import pandas as pd
r=pd.read_csv('raw/orders.csv'); utc=r.created_at.str.endswith('Z')
ts=pd.to_datetime(r.created_at.str.rstrip('Z').str.replace('T',' '))+pd.to_timedelta(utc*330,unit='min')
d=r.assign(ts=ts).drop_duplicates('order_id'); d=d[(d.status=='DELIVERED')&~d.is_test]
s=d[d.ts>='2026-09-28']; n=s[s.ts.dt.hour<4]
cm=(.22*(n.gmv-n.discount)+n.delivery_fee-58-7).sum()-16*56*2300
o=pd.read_parquet('data/orders_clean.parquet')
assert len(d)==len(o); assert abs(cm/len(n)-o[o.since_launch&o.is_night].cm.mean())<1e-6
print('cross-check OK', len(d), round(cm/len(n),2))
x=o[o.since_launch&o.is_night]
var25=(x.net_revenue-x.delivery_fee+25-x.rider_cost-x.packaging).groupby(x.city).mean()
per=x.groupby('city').size()/(56*x.groupby('city').store_id.nunique())
print(pd.DataFrame({'orders_per_store_night':per,'var_at_25':var25,'cm_at_25':var25-2300/per,'breakeven':2300/var25}).round(1))
