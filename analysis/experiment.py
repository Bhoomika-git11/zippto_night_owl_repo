"""Unit economics, experiment readout, bonus analyses. Run from repo root after build.py."""
import pandas as pd, numpy as np, duckdb
from scipy import stats
o = pd.read_parquet('data/orders_clean.parquet')
a = pd.read_csv('raw/experiment_assignment.csv'); cu = pd.read_csv('raw/customers.csv')
o['band'] = pd.cut(o.hr,[-1,3,5,11,16,21,23],labels=['00-04 night','04-06','06-12','12-17','17-22','22-24'])
P = lambda title, x: print(f'\n## {title}\n{x.to_string() if hasattr(x,"to_string") else x}')
s = o[o.since_launch]
o['var_cm'] = o.net_revenue-o.rider_cost-o.packaging; s = o[o.since_launch]
P('band', s.groupby('band',observed=True).agg(n=('cm','size'),gmv=('gmv','mean'),disc=('discount','mean'),net=('net_revenue','mean'),rider=('rider_cost','mean'),store=('store_cost','mean'),var_cm=('var_cm','mean'),cm=('cm','mean'),refund=('refund','mean')).round(2))
P('city x band cm', s.pivot_table('cm','city','band',observed=True).round(1))
P('cm after full refunds', (s.cm-s.refund).groupby([s.is_night]).mean())
P('cm after full refunds night city', (s.cm-s.refund)[s.is_night].groupby(s.city).mean())
n = s[s.is_night]
w = n.groupby('week').agg(orders=('cm','size'),var_cm=('var_cm','mean'),cm=('cm','mean'))
w['per_store_night']=w.orders/n.store_id.nunique()/7; P('weekly night',w.round(2))
P('night stores', (n.store_id.nunique(), 56*n.store_id.nunique()*2300, n.cm.sum(), n.var_cm.sum()))
g = n.groupby('store_id').agg(n=('cm','size'),var=('var_cm','mean'),cm=('cm','mean'),city=('city','first')); g['per_night']=g.n/56; g['breakeven']=2300/g['var']; P('stores',g.round(1))
P('night by group', n.groupby('grp')[['gmv','delivery_fee','var_cm','cm']].mean().round(2))
# ---- randomisation
u = a.merge(cu,on='customer_id')
pre = o[~o.since_launch].groupby('customer_id').agg(pre_orders=('gmv','size'),pre_gmv=('gmv','sum'))
u = u.merge(pre,on='customer_id',how='left').fillna({'pre_orders':0,'pre_gmv':0})
u['tenure']=(pd.Timestamp('2026-09-28')-pd.to_datetime(u.signup_date)).dt.days
T = u.experiment_group=='free_delivery'
P('SRM p', (T.sum(), (~T).sum(), stats.chisquare([T.sum(),(~T).sum()]).pvalue))
ct = pd.crosstab(u.city,u.experiment_group); P('city', ct); P('city p', stats.chi2_contingency(ct)[1])
for c in ['pre_orders','pre_gmv','tenure']:
    x,y=u[T][c],u[~T][c]; P('balance '+c,(x.mean(),y.mean(),stats.ttest_ind(x,y,equal_var=False).pvalue,(x.mean()-y.mean())/u[c].std()))
# ---- effects per assigned user (intent to treat)
def agg(d, name):
    return d.groupby('customer_id').agg(**{name+'_n':('gmv','size'),name+'_gmv':('gmv','sum'),name+'_cm':('cm','sum'),name+'_var':('var_cm','sum'),name+'_ref':('refund','sum')})
u = u.set_index('customer_id').join([agg(n,'night'),agg(s[~s.is_night],'day'),agg(s,'all')]).fillna(0)
u['conv']=(u.night_n>0).astype(float); T=u.experiment_group=='free_delivery'
rows=[]
def add(name,x,y):
    d=x.mean()-y.mean(); se=np.sqrt(x.var()/len(x)+y.var()/len(y))
    rows.append((name,x.mean(),y.mean(),d,d-1.96*se,d+1.96*se,100*d/y.mean(),2*stats.norm.sf(abs(d/se))))
for m in ['conv','night_n','night_gmv','night_var','day_n','all_n','all_var','all_cm','all_ref']:
    add(m,u[T][m],u[~T][m])
# ratio metrics: cluster (customer) level delta method
def ratio(num,den,name):
    r=[]
    for k in (T,~T):
        x,y=u[k][num],u[k][den]; R=x.sum()/y.sum(); r.append((R,(x-R*y).var()/len(x)/y.mean()**2))
    d=r[0][0]-r[1][0]; se=np.sqrt(r[0][1]+r[1][1])
    rows.append((name,r[0][0],r[1][0],d,d-1.96*se,d+1.96*se,100*d/r[1][0],2*stats.norm.sf(abs(d/se))))
ratio('night_gmv','night_n','night_AOV'); ratio('night_var','night_n','night_var_cm_per_order'); ratio('night_n','conv','nights_per_buyer')
E=pd.DataFrame(rows,columns='metric free control diff lo hi lift_pct p'.split()).set_index('metric'); P('effects',E.round(5)); E.to_csv('analysis/experiment_results.csv')
# relative-lift CI for the headline
x,y=u[T].night_n,u[~T].night_n; R=x.mean()/y.mean(); se=np.sqrt(x.var()/len(x)/x.mean()**2+y.var()/len(y)/y.mean()**2)
P('lift CI', (100*(R-1), 100*(R*np.exp(-1.96*se)-1), 100*(R*np.exp(1.96*se)-1)))
# ---- novelty
N=u.experiment_group.value_counts(); W=[]
for wk,d in n.groupby('week'):
    c=d.groupby(['customer_id']).size().reindex(u.index,fill_value=0)
    x,y=c[T],c[~T]; R=x.mean()/y.mean(); se=np.sqrt(x.var()/len(x)/x.mean()**2+y.var()/len(y)/y.mean()**2)
    W.append((wk-8,x.mean(),y.mean(),100*(R-1),100*(R*np.exp(-1.96*se)-1),100*(R*np.exp(1.96*se)-1),se))
W=pd.DataFrame(W,columns='week free control lift lo hi se'.split()); P('weekly lift',W.round(3))
X=np.c_[np.ones(8),W.week]; wt=np.diag(1/W.se**2); V=np.linalg.inv(X.T@wt@X); b=V@X.T@wt@np.log(1+W.lift/100)
P('novelty slope (log-lift per week), se, p',(b[1],V[1,1]**.5,2*stats.norm.sf(abs(b[1])/V[1,1]**.5)))
W.drop(columns='se').to_csv('analysis/weekly_lift.csv',index=False)
# ---- bonus 1: day behaviour of night users (descriptive, difference-in-differences)
o2=o.assign(u_night=o.customer_id.isin(n.customer_id))
allc=cu.customer_id; nu=set(n.customer_id)
dd=o2[~o2.is_night].groupby(['customer_id','since_launch']).size().unstack(fill_value=0).reindex(allc,fill_value=0)
P('day orders pre/post by night user', dd.groupby(dd.index.isin(nu)).mean())
# ---- bonus 2: 4-week night forecast: weekday factor x recent level; backtest on last 2 weeks
daily=n.groupby('order_date').size(); daily.index=pd.to_datetime(daily.index)
def fc(train,idx):
    wk=train.resample('W-SUN').sum(); f=train.groupby(train.index.dayofweek).mean()/train.mean()
    level=wk.tail(4).mean()/7
    return pd.Series(level*f.reindex(idx.dayofweek).values,idx)
bt=fc(daily[:-14],daily[-14:].index); err=(abs(bt-daily[-14:])/daily[-14:]).mean()
idx=pd.date_range(daily.index[-1]+pd.Timedelta('1D'),periods=28); f=fc(daily,idx)
res=daily-fc(daily,daily.index); q=res.tail(28).abs().quantile(.9)
F=pd.DataFrame({'date':idx,'forecast':f.round(),'low':(f-q).round(),'high':(f+q).round()}); F.to_csv('analysis/night_forecast.csv',index=False)
P('weekly orders',daily.resample('W-SUN').sum()); P('backtest MAPE, q, weekly forecast',(err,q,F.forecast.sum()/4))
