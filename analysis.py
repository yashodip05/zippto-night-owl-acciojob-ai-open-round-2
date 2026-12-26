#!/usr/bin/env python3
"""Zippto Night Owl — AccioJob Round 2 reproducible analysis.
Definitions (questions.md / cost_sheet.json):
 night = 00:00-04:00 IST; since launch = >=2026-09-28 00:00 IST;
 cleaned = delivered only for order metrics, duplicates/test removed,
 city spellings fixed, timestamps IST; refunds are separate negative
 rows (order_id + '-R', stamped exactly 6h after the original order)
 attributed back to the original order's city/night/launch status.
 Net revenue = 0.22*(GMV-discount)+delivery_fee; packaging Rs7/order;
 rider cost by IST hour; night store cost Rs2,300 per night-enabled
 store per night since launch (all store-nights, incl. zero-order ones).
 Refund margin adjustment = 0.22*refund_GMV (negative; refund rows have
 discount=0, delivery_fee=0), attributed to the original order.
"""
import json, math
from pathlib import Path
import numpy as np, pandas as pd

BASE = Path(__file__).resolve().parent
DATA, OUT = BASE/'data', BASE/'results'
OUT.mkdir(exist_ok=True)
LAUNCH = pd.Timestamp('2026-09-28')
CITY_MAP = {'bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru',
 'mumbai':'Mumbai','bombay':'Mumbai','gurugram':'Gurugram','gurgaon':'Gurugram',
 'hyderabad':'Hyderabad','hyd':'Hyderabad'}

def p_norm(z): return math.erfc(abs(z)/math.sqrt(2))
def welch(a,b):
    a,b=np.asarray(a,float),np.asarray(b,float)
    ma,mb,va,vb,na,nb=a.mean(),b.mean(),a.var(ddof=1),b.var(ddof=1),len(a),len(b)
    se=math.sqrt(va/na+vb/nb); d=ma-mb
    return dict(mean_a=float(ma),mean_b=float(mb),diff=float(d),se=float(se),
                ci95=[float(d-1.96*se),float(d+1.96*se)],z=float(d/se),p=float(p_norm(d/se)),n_a=int(na),n_b=int(nb))
def prop(a_n,a_d,b_n,b_d):
    pa,pb=a_n/a_d,b_n/b_d; d=pa-pb
    se=math.sqrt(pa*(1-pa)/a_d+pb*(1-pb)/b_d)
    return dict(p_a=float(pa),p_b=float(pb),diff_pp=float(100*d),se_pp=float(100*se),
                ci95_pp=[float(100*(d-1.96*se)),float(100*(d+1.96*se))],z=float(d/se),p=float(p_norm(d/se)))

raw = pd.read_csv(DATA/'orders.csv', low_memory=False)
customers = pd.read_csv(DATA/'customers.csv'); stores = pd.read_csv(DATA/'stores.csv')
riders = pd.read_csv(DATA/'riders.csv'); exp = pd.read_csv(DATA/'experiment_assignment.csv')
rider_cost = pd.read_csv(DATA/'cost_rider_by_hour.csv').set_index('hour')['rider_cost_per_order'].to_dict()
cost = json.loads((DATA/'cost_sheet.json').read_text())

o = raw.copy()
o['base_id'] = o['order_id'].str.removesuffix('-R')
o['city_clean'] = o['city'].str.strip().str.lower().map(CITY_MAP)
# timestamps: legacy_pos = UTC (trailing Z), app = IST naive
ist = pd.Series(pd.NaT, index=o.index, dtype='datetime64[ns]')
leg = o['source_system'].eq('legacy_pos')
ist[leg] = pd.to_datetime(o.loc[leg,'created_at'], utc=True).dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
ist[~leg] = pd.to_datetime(o.loc[~leg,'created_at'])
o['ist'] = ist; o['hour'] = o['ist'].dt.hour
o['night'] = o['hour'] < 4; o['since_launch'] = o['ist'] >= LAUNCH

# ---------- M1 data quality ----------
m1 = {}
m1['raw_rows'] = len(o)
m1['raw_by_status'] = o['status'].value_counts().to_dict()
m1['utc_rows_legacy_pos'] = int(leg.sum())
m1['utc_z_suffix_rows'] = int(o['created_at'].str.endswith('Z').sum())
m1['ist_rows_app'] = int((~leg).sum())
m1['city_raw_variants'] = o['city'].value_counts().to_dict()
m1['city_noncanonical_rows'] = int((o['city'] != o['city_clean']).sum())
m1['city_unmapped_rows'] = int(o['city_clean'].isna().sum())
m1['duplicate_extra_rows_same_order_id'] = int(o.duplicated('order_id').sum())
m1['duplicate_ids'] = int(o.loc[o.duplicated('order_id',keep=False),'order_id'].nunique())
m1['duplicate_extra_by_status'] = o[o.duplicated('order_id')]['status'].value_counts().to_dict()
m1['exact_full_row_duplicates'] = int(raw.duplicated().sum())
m1['test_rows_raw'] = int(o['is_test'].sum())
m1['test_by_status'] = o[o['is_test']]['status'].value_counts().to_dict()
m1['refund_rows_raw'] = int(o['status'].eq('REFUNDED').sum())
m1['negative_gmv_rows'] = int((o['gmv']<0).sum())
m1['missing_by_column'] = {k:int(v) for k,v in o.isna().sum().items() if v}
m1['orphan_customer_rows'] = int((~o['customer_id'].isin(customers['customer_id'])).sum())
m1['orphan_store_rows'] = int((~o['store_id'].isin(stores['store_id'])).sum())
m1['orphan_rider_rows'] = int((~o['rider_id'].isin(riders['rider_id'])).sum())
m1['discount_gt_gmv_delivered'] = int(((o['status']=='DELIVERED')&(o['discount']>o['gmv'])).sum())
m1['delivered_minutes_missing_by_status'] = o[o['delivered_minutes'].isna()]['status'].value_counts().to_dict()

# dedupe: keep app (IST-native) copy of each order_id; then drop test rows
o['_pref'] = np.where(o['source_system'].eq('app'),0,1)
dedup = o.sort_values(['order_id','_pref']).drop_duplicates('order_id',keep='first').copy()
m1['rows_after_dedupe'] = len(dedup)
m1['test_rows_after_dedupe'] = int(dedup['is_test'].sum())
clean = dedup[~dedup['is_test']].copy()
m1['rows_after_test_removal'] = len(clean)
m1['clean_by_status'] = clean['status'].value_counts().to_dict()
delivered = clean[clean['status']=='DELIVERED'].copy()
refunds = clean[clean['status']=='REFUNDED'].copy()
cancelled = clean[clean['status']=='CANCELLED'].copy()
m1['clean_delivered'] = len(delivered); m1['clean_refunds'] = len(refunds); m1['clean_cancelled'] = len(cancelled)
# refund linkage checks
orig = delivered.set_index('order_id')
refunds['orig_ist'] = refunds['base_id'].map(orig['ist'])
refunds['orig_night'] = refunds['base_id'].map(orig['night'])
refunds['orig_since_launch'] = refunds['base_id'].map(orig['since_launch'])
refunds['orig_city'] = refunds['base_id'].map(orig['city_clean'])
refunds['orig_store'] = refunds['base_id'].map(orig['store_id'])
m1['refund_rows_linked_to_delivered'] = int(refunds['orig_ist'].notna().sum())
m1['refund_stamp_hours_after_original'] = sorted(((refunds['ist']-refunds['orig_ist']).dt.total_seconds()/3600).unique().tolist())
m1['refund_partial_ratio_mean'] = float((-refunds['gmv']/refunds['base_id'].map(orig['gmv'])).mean())

# ---------- margin build ----------
for d in (delivered,):
    d['net_revenue'] = 0.22*(d['gmv']-d['discount']) + d['delivery_fee']
    d['rider_cost'] = d['hour'].map(rider_cost)
    d['contribution_pre_store'] = d['net_revenue'] - d['rider_cost'] - cost['packaging_cost_per_order']
refunds['margin_adj'] = 0.22*refunds['gmv']   # negative
# attach refund adjustment to original delivered order
adj = refunds.groupby('base_id')['margin_adj'].sum()
delivered['refund_margin_adj'] = delivered['order_id'].map(adj).fillna(0.0)
delivered['contribution_pre_store_incl_refunds'] = delivered['contribution_pre_store'] + delivered['refund_margin_adj']

sl = delivered[delivered['since_launch']].copy()
night_sl, day_sl = sl[sl['night']], sl[~sl['night']]
nights = pd.date_range(LAUNCH, sl.loc[sl['night'],'ist'].dt.normalize().max(), freq='D')
n_nights = len(nights)
night_stores = stores[stores['night_enabled']]
store_night_cost_total = len(night_stores)*n_nights*cost['night_store_cost_per_store_per_night_inr']
# zero-order store-nights
sn = night_sl.groupby(['store_id',night_sl['ist'].dt.normalize()]).size()
all_sn = pd.MultiIndex.from_product([night_stores['store_id'],nights])
zero_sn = int((~all_sn.isin(sn.index)).sum())

def margin_block(df, store_cost_total=0.0):
    n=len(df)
    return dict(orders=int(n), gmv=float(df['gmv'].sum()), aov=float(df['gmv'].mean()),
        discount=float(df['discount'].sum()), delivery_fee=float(df['delivery_fee'].sum()),
        net_revenue=float(df['net_revenue'].sum()), rider_cost=float(df['rider_cost'].sum()),
        packaging=float(cost['packaging_cost_per_order']*n),
        refund_margin_adj=float(df['refund_margin_adj'].sum()),
        contribution_pre_store=float(df['contribution_pre_store'].sum()),
        contribution_pre_store_incl_refunds=float(df['contribution_pre_store_incl_refunds'].sum()),
        night_store_cost=float(store_cost_total),
        margin_per_order_pre_store=float(df['contribution_pre_store'].mean()),
        margin_per_order_incl_refunds_pre_store=float(df['contribution_pre_store_incl_refunds'].mean()),
        margin_per_order_final=float((df['contribution_pre_store_incl_refunds'].sum()-store_cost_total)/n),
        margin_per_order_final_excl_refunds=float((df['contribution_pre_store'].sum()-store_cost_total)/n))

M2 = {'nights_since_launch':int(n_nights),'night_enabled_stores':int(len(night_stores)),
      'store_nights':int(len(night_stores)*n_nights),'zero_order_store_nights':zero_sn,
      'night_store_cost_total':float(store_night_cost_total),
      'store_cost_per_night_order':float(store_night_cost_total/len(night_sl)),
      'night':margin_block(night_sl,store_night_cost_total),'day':margin_block(day_sl,0.0)}
# by hour band and city
bands=[(0,4,'00-04 night'),(4,8,'04-08'),(8,12,'08-12'),(12,16,'12-16'),(16,20,'16-20'),(20,24,'20-24')]
rows=[]
for lo,hi,label in bands:
    d=sl[(sl['hour']>=lo)&(sl['hour']<hi)]
    sc = store_night_cost_total if lo==0 else 0.0
    rows.append(dict(hour_band=label,**margin_block(d,sc)))
hour_band=pd.DataFrame(rows); hour_band.to_csv(OUT/'margin_by_hour_band.csv',index=False)
rows=[]
for city,d in sl.groupby('city_clean'):
    for is_night,dd in d.groupby('night'):
        sc = (night_stores['city'].eq(city).sum()*n_nights*2300.0) if is_night else 0.0
        rows.append(dict(city=city,period='night' if is_night else 'day',**margin_block(dd,sc)))
city_period=pd.DataFrame(rows); city_period.to_csv(OUT/'margin_by_city_period.csv',index=False)
by_hour = sl.groupby('hour').agg(orders=('order_id','count'),aov=('gmv','mean'),
    margin_pre_store=('contribution_pre_store_incl_refunds','mean'))
by_hour.to_csv(OUT/'margin_by_hour.csv')

# ---------- 12 questions ----------
ref_sl = refunds[refunds['orig_since_launch']]
Q={}
Q['Q1_delivered_after_cleaning_all_16wk']=int(len(delivered))
net_gmv_city={}
for city in sorted(sl['city_clean'].unique()):
    g=sl[sl['city_clean']==city]['gmv'].sum(); r=ref_sl[ref_sl['orig_city']==city]['gmv'].sum()
    net_gmv_city[city]=dict(delivered_gmv=float(g),refunds_gmv=float(r),net_gmv=float(g+r))
Q['Q2_net_gmv_by_city_since_launch']=dict(sorted(net_gmv_city.items(),key=lambda kv:-kv[1]['net_gmv']))
Q['Q3_night_share_pct']=float(100*len(night_sl)/len(sl)); Q['Q3_counts']=dict(night=int(len(night_sl)),day=int(len(day_sl)),total=int(len(sl)))
Q['Q4_aov']=dict(night=float(night_sl['gmv'].mean()),day=float(day_sl['gmv'].mean()))
Q['Q5_on_time_pct']=dict(
  night=float(100*(night_sl['delivered_minutes']<=night_sl['promised_minutes']).mean()),
  day=float(100*(day_sl['delivered_minutes']<=day_sl['promised_minutes']).mean()))
Q['Q6_margin_per_order']=dict(night=M2['night']['margin_per_order_final'],day=M2['day']['margin_per_order_final'],
  night_excl_refund_adj=M2['night']['margin_per_order_final_excl_refunds'],
  day_excl_refund_adj=M2['day']['margin_per_order_final_excl_refunds'])
city_night=city_period[city_period['period']=='night'].sort_values('margin_per_order_final')
Q['Q7_most_negative_city_night']=city_night.iloc[0][['city','margin_per_order_final','orders']].to_dict()
nc=night_sl.groupby('customer_id').size()
Q['Q8_night_repeat']=dict(night_customers=int(len(nc)),repeat_customers=int((nc>=2).sum()),
                           repeat_rate_pct=float(100*(nc>=2).mean()))
def refund_rate(is_night):
    d=sl[sl['night']==is_night]; r=ref_sl[ref_sl['orig_night']==is_night]
    return dict(refunded_gmv_abs=float(-r['gmv'].sum()),delivered_gmv=float(d['gmv'].sum()),
                refund_rows=int(len(r)),rate_pct=float(100*(-r['gmv'].sum())/d['gmv'].sum()))
Q['Q9_refund_rate']=dict(night=refund_rate(True),day=refund_rate(False))
Q['Q10_duplicate_rows_removed']=m1['duplicate_extra_rows_same_order_id']
Q['Q11_raw_utc_rows']=m1['utc_rows_legacy_pos']

# ---------- M4 experiment (unit = assigned user) ----------
users=exp.merge(customers,on='customer_id',how='left')
pre=delivered[~delivered['since_launch']]
pre_u=pre.groupby('customer_id').agg(pre_orders=('order_id','count'),pre_gmv=('gmv','sum'),pre_aov=('gmv','mean'))
night_u=night_sl.groupby('customer_id').agg(night_orders=('order_id','count'),night_gmv=('gmv','sum'),
    night_aov=('gmv','mean'),night_margin_pre_store=('contribution_pre_store_incl_refunds','sum'),
    night_fee=('delivery_fee','sum'))
day_u=day_sl.groupby('customer_id').agg(day_orders_sl=('order_id','count'),day_gmv_sl=('gmv','sum'))
users=users.join(pre_u,on='customer_id').join(night_u,on='customer_id').join(day_u,on='customer_id')
for c in ['pre_orders','pre_gmv','night_orders','night_gmv','night_margin_pre_store','night_fee','day_orders_sl','day_gmv_sl']:
    users[c]=users[c].fillna(0)
users['converted_night']=(users['night_orders']>0).astype(int)
users['night_margin_alloc_store']=users['night_margin_pre_store']-users['night_orders']*M2['store_cost_per_night_order']
users.to_csv(OUT/'experiment_user_level.csv',index=False)
g={k:v for k,v in users.groupby('experiment_group')}
free,ctrl=g['free_delivery'],g['control']
Q['Q12_night_orders_per_assigned_user']=dict(free_delivery=float(free['night_orders'].mean()),
  control=float(ctrl['night_orders'].mean()),
  lift_pct=float(100*(free['night_orders'].mean()/ctrl['night_orders'].mean()-1)),
  free_orders=int(free['night_orders'].sum()),control_orders=int(ctrl['night_orders'].sum()),
  free_users=int(len(free)),control_users=int(len(ctrl)))
M4={}
M4['group_sizes']={k:int(len(v)) for k,v in g.items()}
M4['balance_city_pct']={k:(v['city'].value_counts(normalize=True)*100).round(3).to_dict() for k,v in g.items()}
for col in ['pre_orders','pre_gmv','pre_aov']:
    M4[f'balance_{col}']=welch(free[col].dropna(),ctrl[col].dropna())
M4['balance_pre_active']=prop(int((free['pre_orders']>0).sum()),len(free),int((ctrl['pre_orders']>0).sum()),len(ctrl))
M4['conversion_any_night_order']=prop(int(free['converted_night'].sum()),len(free),int(ctrl['converted_night'].sum()),len(ctrl))
M4['frequency_orders_per_assigned_user']=welch(free['night_orders'],ctrl['night_orders'])
M4['frequency_orders_per_active_user']=welch(free.loc[free['night_orders']>0,'night_orders'],ctrl.loc[ctrl['night_orders']>0,'night_orders'])
# AOV at order level (cluster caveat) and user level
fo=night_sl[night_sl['customer_id'].isin(free['customer_id'])]; co=night_sl[night_sl['customer_id'].isin(ctrl['customer_id'])]
M4['aov_order_level']=welch(fo['gmv'],co['gmv'])
M4['aov_user_level_active']=welch(free.loc[free['night_orders']>0,'night_aov'],ctrl.loc[ctrl['night_orders']>0,'night_aov'])
M4['margin_per_order_pre_store']=welch(fo['contribution_pre_store_incl_refunds'],co['contribution_pre_store_incl_refunds'])
alloc=M2['store_cost_per_night_order']
M4['margin_per_order_alloc_store']=welch(fo['contribution_pre_store_incl_refunds']-alloc,co['contribution_pre_store_incl_refunds']-alloc)
M4['margin_per_assigned_user_pre_store']=welch(free['night_margin_pre_store'],ctrl['night_margin_pre_store'])
M4['margin_per_assigned_user_alloc_store']=welch(free['night_margin_alloc_store'],ctrl['night_margin_alloc_store'])
M4['gmv_per_assigned_user']=welch(free['night_gmv'],ctrl['night_gmv'])
M4['fee_per_night_order']=dict(free=float(fo['delivery_fee'].mean()),control=float(co['delivery_fee'].mean()))
# novelty by week since launch (weeks 1-8)
tmp=night_sl.merge(exp,on='customer_id')
tmp['week']=((tmp['ist']-LAUNCH).dt.days//7)+1
nov=[]
for wk,d in tmp.groupby('week'):
    f=d[d['experiment_group']=='free_delivery']; c=d[d['experiment_group']=='control']
    nov.append(dict(week=int(wk),week_start=str((LAUNCH+pd.Timedelta(days=7*(wk-1))).date()),
      free_orders=int(len(f)),control_orders=int(len(c)),
      free_per_user=float(len(f)/len(free)),control_per_user=float(len(c)/len(ctrl)),
      lift_pct=float(100*((len(f)/len(free))/(len(c)/len(ctrl))-1)),
      free_active_users=int(f['customer_id'].nunique()),control_active_users=int(c['customer_id'].nunique())))
novelty=pd.DataFrame(nov); novelty.to_csv(OUT/'experiment_by_week.csv',index=False)
M4['novelty_by_week']=nov
# first-half vs second-half lift
for label,wks in [('weeks1_4',[1,2,3,4]),('weeks5_8',[5,6,7,8])]:
    d=tmp[tmp['week'].isin(wks)]; f=(d['experiment_group']=='free_delivery').sum(); c=(d['experiment_group']=='control').sum()
    M4[label+'_lift_pct']=float(100*((f/len(free))/(c/len(ctrl))-1))

# ---------- bonus ----------
bonus={}
night_users=set(nc.index)
users['is_night_user']=users['customer_id'].isin(night_users)
for label,d in users.groupby('is_night_user'):
    bonus['night_users' if label else 'non_night_users']=dict(users=int(len(d)),
      day_orders_per_user_sl=float(d['day_orders_sl'].mean()),day_gmv_per_user_sl=float(d['day_gmv_sl'].mean()),
      pre_orders_per_user=float(d['pre_orders'].mean()))
# DiD: day orders/week, 8wk pre vs 8wk post, night adopters vs others (descriptive, selection caveat)
bonus['did_day_orders_per_week']=dict(
  night_users_pre=float(users[users['is_night_user']]['pre_orders'].mean()/8),
  night_users_post=float(users[users['is_night_user']]['day_orders_sl'].mean()/8),
  others_pre=float(users[~users['is_night_user']]['pre_orders'].mean()/8),
  others_post=float(users[~users['is_night_user']]['day_orders_sl'].mean()/8))
b=bonus['did_day_orders_per_week']
bonus['did_estimate']=(b['night_users_post']-b['night_users_pre'])-(b['others_post']-b['others_pre'])
# forecast: weekly night orders, OLS trend on 8 weeks
weekly=tmp.groupby('week').size().reindex(range(1,9))
x=np.arange(1,9); X=np.column_stack([np.ones(8),x])
beta,*_=np.linalg.lstsq(X,weekly.values,rcond=None)
resid=weekly.values-X@beta; s2=(resid@resid)/(8-2)
fc=[]
for wk in range(9,13):
    xv=np.array([1,wk]); yhat=float(xv@beta)
    se=float(math.sqrt(s2*(1+xv@np.linalg.inv(X.T@X)@xv)))
    fc.append(dict(week=wk,week_start=str((LAUNCH+pd.Timedelta(days=7*(wk-1))).date()),
                   forecast_orders=yhat,pi95=[yhat-2.447*se,yhat+2.447*se]))
bonus['weekly_night_orders']={int(k):int(v) for k,v in weekly.items()}
bonus['forecast_4wk']=dict(intercept=float(beta[0]),slope_per_week=float(beta[1]),residual_sd=float(math.sqrt(s2)),weeks=fc)
daily=night_sl.groupby(night_sl['ist'].dt.date).size()
bonus['night_orders_per_night_mean']=float(daily.mean()); bonus['night_orders_per_night_sd']=float(daily.std())

checks=dict(
 raw_equals_dedup_plus_duplicates=bool(m1['raw_rows']==m1['rows_after_dedupe']+m1['duplicate_extra_rows_same_order_id']),
 clean_equals_status_sum=bool(m1['rows_after_test_removal']==sum(m1['clean_by_status'].values())),
 night_plus_day_equals_since_launch=bool(len(night_sl)+len(day_sl)==len(sl)),
 experiment_orders_equals_night_orders=bool(Q['Q12_night_orders_per_assigned_user']['free_orders']+Q['Q12_night_orders_per_assigned_user']['control_orders']==len(night_sl)),
 city_net_gmv_sums=bool(abs(sum(v['net_gmv'] for v in net_gmv_city.values())-(sl['gmv'].sum()+ref_sl['gmv'].sum()))<0.01),
 hour_band_orders_sum=bool(hour_band['orders'].sum()==len(sl)),
 weekly_night_sum=bool(weekly.sum()==len(night_sl)),
 refund_all_linked=bool(m1['refund_rows_linked_to_delivered']==len(refunds)))

results=dict(M1=m1,M2=M2,questions=Q,M4_experiment=M4,bonus=bonus,checks=checks)
(OUT/'results.json').write_text(json.dumps(results,indent=1,default=str))
pd.DataFrame([dict(question=k,answer=json.dumps(v,default=str)) for k,v in Q.items()]).to_csv(OUT/'answers_12.csv',index=False)
print(json.dumps(dict(checks=checks,Q1=Q['Q1_delivered_after_cleaning_all_16wk'],
  Q3=Q['Q3_night_share_pct'],Q6=Q['Q6_margin_per_order'],Q12=Q['Q12_night_orders_per_assigned_user']),indent=1))
