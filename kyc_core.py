"""Pure Python catalogue, feature engineering and conservative recommendation rules."""
from pathlib import Path
import math, re
import numpy as np
import pandas as pd
from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Literal
ROOT = Path(__file__).resolve().parent
def initialize_directories(root=ROOT):
    for name in ('datasets', 'notebooks', 'models', 'results', 'backend', 'tests'):
        (root / name).mkdir(parents=True, exist_ok=True)


DATA = ROOT / 'datasets/plants_master.csv'
NUMERIC = ['sunlight_hours_min','temperature_min','temperature_max','ph_min','ph_max','pot_diameter_min_cm','pot_depth_min_cm','pot_volume_min_l','spacing_cm','water_check_days']
FEATURES = ['light_margin_hours','light_type_match','temperature_margin_c','ph_margin','diameter_margin_cm','depth_margin_cm','volume_margin_l','space_margin_m2','water_margin_days','location_match','drainage_match','support_match','season_match']
HARD = ['light_margin_hours','light_type_match','diameter_margin_cm','depth_margin_cm','volume_margin_l','space_margin_m2','water_margin_days','location_match','drainage_match','support_match']
BINARY = {'light_type_match','location_match','drainage_match','support_match','season_match'}
class Garden(BaseModel):
    location: Literal['indoor','balcony','terrace'] = 'balcony'
    sunlight_hours: float = Field(4,ge=0,le=16)
    indirect_light: bool = True
    temperature_c: float = Field(26,ge=0,le=55)
    ph: float | None = Field(6.5,ge=0,le=14)
    diameter_cm: float = Field(30,gt=0,le=200)
    depth_cm: float = Field(25,gt=0,le=200)
    volume_l: float = Field(12,gt=0,le=2000)
    space_m2: float = Field(2,gt=0,le=500)
    water_check_days: int = Field(1,ge=1,le=30)
    month: int = Field(11,ge=1,le=12)
    drainage: bool = True
    support: bool = True
    pet_safe_only: bool = False
    child_safe_only: bool = False
    category: str = 'all'

    @field_validator(
        'sunlight_hours', 'temperature_c', 'ph', 'diameter_cm', 'depth_cm',
        'volume_l', 'space_m2', 'water_check_days', 'month', mode='before',
    )
    @classmethod
    def reject_boolean_measurements(cls, value):
        if isinstance(value, bool):
            raise ValueError('Enter a numeric measurement.')
        return value

    @model_validator(mode='after')
    def geometry(self):
        if self.volume_l > math.pi*(self.diameter_cm/2)**2*self.depth_cm/1000*1.01:
            raise ValueError('Volume exceeds cylindrical pot envelope; enter inside dimensions and actual capacity.')
        if self.space_m2 < math.pi*(self.diameter_cm/200)**2:
            raise ValueError('Available area is smaller than pot footprint.')
        return self

def load_catalogue(path=DATA):
    df=pd.read_csv(path,encoding='utf-8-sig',dtype=str,keep_default_na=False)
    for new,old in [('temperature_min','temperature_min_c'),('temperature_max','temperature_max_c'),('data_source','source_urls')]:
        if new not in df and old in df: df[new]=df[old]
    required=set(NUMERIC)-{'water_check_days'} | {'plant_id','common_name','scientific_name','category','sunlight_class','hyderabad_sowing_months','toxicity_pets','toxicity_children','indoor_suitable','balcony_suitable','terrace_suitable','data_source','confidence'}
    if missing:=required-set(df): raise ValueError(f'Missing columns: {sorted(missing)}')
    df = df.drop_duplicates().reset_index(drop=True)
    if df.plant_id.str.strip().eq('').any() or df.plant_id.duplicated().any(): raise ValueError('Plant IDs must be nonempty and unique.')
    for col in NUMERIC:
        if col not in df: df[col]=''
        values = df[col].str.strip()
        missing = values.str.lower().isin({'', 'unknown', 'not_applicable', 'n/a', 'na', 'nan'})
        try:
            df[col] = pd.to_numeric(values.mask(missing), errors='raise')
        except ValueError as error:
            raise ValueError(f'Invalid numeric value in {col}: {error}') from error
        if np.isinf(df[col]).any():
            raise ValueError(f'Infinite numeric value in {col}')
    for lo,hi in [('temperature_min','temperature_max'),('ph_min','ph_max')]:
        if (df[lo]>df[hi]).any(): raise ValueError(f'Invalid bounds {lo}/{hi}')
    return df

def txt(v): return str(v).strip().lower()
def truth(v):
    s=txt(v)
    return 1.0 if s in {'yes','true','1','1.0'} else 0.0 if s in {'no','false','0','0.0'} else np.nan

def make_features(g:Garden, plants:pd.DataFrame):
    p=plants.reset_index(drop=True)
    out=pd.DataFrame(index=p.index)
    out['light_margin_hours']=g.sunlight_hours-p.sunlight_hours_min
    # Indirect light and direct sunshine are distinct; avoid inventing equivalences.
    light=p.sunlight_class.str.lower()
    indirect=light.str.contains('indirect|gentle direct',regex=True)
    out['light_type_match']=np.where(indirect,np.where(g.indirect_light & (g.sunlight_hours<=3),1.,0.),np.where(p.sunlight_hours_min.notna(),1.,np.nan))
    out.loc[indirect,'light_margin_hours']=np.nan
    out['temperature_margin_c']=np.minimum(g.temperature_c-p.temperature_min,p.temperature_max-g.temperature_c)
    out['ph_margin']=np.nan if g.ph is None else np.minimum(g.ph-p.ph_min,p.ph_max-g.ph)
    out['diameter_margin_cm']=g.diameter_cm-p.pot_diameter_min_cm
    out['depth_margin_cm']=g.depth_cm-p.pot_depth_min_cm
    out['volume_margin_l']=g.volume_l-p.pot_volume_min_l
    out['space_margin_m2']=g.space_m2-(p.spacing_cm/100)**2
    out['water_margin_days']=p.water_check_days-g.water_check_days
    out['location_match']=p[g.location+'_suitable'].map(truth)
    dr=p.get('drainage_required',pd.Series('',index=p.index)).map(truth)
    su=p.get('support_needed',pd.Series('',index=p.index)).map(truth)
    out['drainage_match']=np.where(dr==1,float(g.drainage),np.where(dr==0,1.,np.nan))
    out['support_match']=np.where(su==1,float(g.support),np.where(su==0,1.,np.nan))
    def month_fit(s):
        s=txt(s)
        if not re.fullmatch(r'\d{1,2}(?:[;,\s]+\d{1,2})*',s): return np.nan
        nums={int(x) for x in re.findall(r'\d+',s)}
        return float(g.month in nums) if nums and all(1<=n<=12 for n in nums) else np.nan
    out['season_match']=p.hyderabad_sowing_months.map(month_fit)
    return out[FEATURES]

def hard_fail(x):
    return pd.DataFrame({k:(x[k]<1 if k in BINARY else x[k]<0) for k in HARD})

def synthetic_labels(x):
    """Deterministic heuristic teacher, NOT observed plant outcomes."""
    fail=hard_fail(x).any(axis=1)
    # Unknown preferences are not treated as positive evidence. Allow limited deviations
    # for one soft condition; season is relevant only where recorded.
    temp=x.temperature_margin_c; ph=x.ph_margin; season=x.season_match
    soft=(temp.lt(0).astype(int)+ph.lt(0).astype(int)+season.eq(0).astype(int))
    supported=temp.notna() & ph.notna()
    return ((~fail)&supported&(temp>=-2)&(ph>=-.3)&(soft<=1)).astype(int)

def generate_profiles(n=500,seed=42):
    rng=np.random.default_rng(seed)
    for i in range(n):
        loc=str(rng.choice(['indoor','balcony','terrace'],p=[.25,.45,.30]))
        d=float(rng.choice([15,20,25,30,35,40,50,60,75])); depth=float(rng.choice([15,20,25,30,40,50,60]))
        v=round(math.pi*(d/2)**2*depth/1000*.78,2)
        yield f'G{i:05d}',Garden(location=loc,sunlight_hours=float(rng.uniform(0,3) if loc=='indoor' else rng.uniform(2,10)),indirect_light=bool(rng.random()<.9),temperature_c=float(rng.uniform(16,39)),ph=float(rng.uniform(5.2,8)),diameter_cm=d,depth_cm=depth,volume_l=v,space_m2=max(float(rng.uniform(.3,8)),math.pi*(d/200)**2),water_check_days=int(rng.choice([1,2,3,5],p=[.55,.25,.15,.05])),month=int(rng.integers(1,13)),drainage=bool(rng.random()<.95),support=bool(rng.random()<.8))

def generate_training(plants,n=500,seed=42):
    rows=[]
    for gid,g in generate_profiles(n,seed):
        x=make_features(g,plants)
        x.insert(0,'plant_id',plants.plant_id.to_numpy()); x.insert(0,'profile_id',gid)
        x['label']=synthetic_labels(x); x['label_source']='synthetic_rule_teacher'
        rows.append(x)
    return pd.concat(rows,ignore_index=True)

def record(row):
    return {str(k):(None if pd.isna(v) else v.item() if isinstance(v,np.generic) else v) for k,v in row.items()}

def recommend(g,plants,pipeline,limit=10):
    x=make_features(g,plants); fail=hard_fail(x)
    probs=pipeline.predict_proba(x)[:,list(pipeline.classes_).index(1)]
    matches=[]; excluded=[]
    for i,p in plants.reset_index(drop=True).iterrows():
        reasons=fail.columns[fail.iloc[i]].tolist()
        if g.category!='all' and p.category!=g.category: reasons.append('category preference')
        if g.pet_safe_only and txt(p.toxicity_pets) not in {'non_toxic_cats_dogs','non-toxic cats and dogs'}: reasons.append('pet safety not verified')
        if g.child_safe_only and txt(p.toxicity_children) not in {'verified_non_toxic_children'}: reasons.append('child safety not verified')
        if reasons: excluded.append({'plant_id':p.plant_id,'reasons':reasons}); continue
        missing=[k for k in FEATURES if pd.isna(x.iloc[i][k]) and not(k=='light_margin_hours' and ('indirect' in txt(p.sunlight_class) or 'gentle direct' in txt(p.sunlight_class)))]
        warnings=['Provisional catalogue requirements; model trained on synthetic labels.']
        if missing: warnings.append('Unverified or unavailable checks: '+', '.join(missing))
        if g.location in {'terrace','balcony'} and g.volume_l>=30: warnings.append('Obtain independent load/structural review; 30 L is a demo review trigger, not a safe load limit.')
        if x.iloc[i].temperature_margin_c<0: warnings.append('Outside listed preferred temperature range.')
        if x.iloc[i].ph_margin<0: warnings.append('Outside listed pH range.')
        if x.iloc[i].season_match==0: warnings.append('Outside listed Hyderabad sowing months.')
        matches.append({'plant_id':p.plant_id,'common_name':p.common_name,'category':p.category,'score':float(probs[i]),'confidence':p.confidence,'status':'conditional','checks':record(x.iloc[i]),'warnings':warnings,'estimated_fields':p.get('estimated_fields','')})
    matches.sort(key=lambda r:(-r['score'],r['plant_id']))
    return {'matches':matches[:limit],'eligible_count':len(matches),'excluded':excluded,'score_meaning':'Model score for synthetic-rule suitability, not probability of actual growth success.'}

def robustness(g,plants,pipeline,trials=100,seed=42):
    rng=np.random.default_rng(seed); base=[r['plant_id'] for r in recommend(g,plants,pipeline,3)['matches']]
    tops={}; retained=exact=empty=invalid=0; overlap=0.; valid=0
    for _ in range(trials):
        a=g.model_dump(); a.update(sunlight_hours=float(np.clip(g.sunlight_hours+rng.uniform(-1,1),0,16)),temperature_c=float(np.clip(g.temperature_c+rng.uniform(-2,2),0,55)),depth_cm=max(.1,g.depth_cm+rng.uniform(-2,2)),volume_l=g.volume_l*rng.uniform(.9,1.1))
        a['water_check_days'] = int(np.clip(g.water_check_days + rng.integers(-1, 2), 1, 30))
        a['diameter_cm'] = float(np.clip(g.diameter_cm + rng.uniform(-2, 2), .1, 200))
        if g.ph is not None: a['ph']=float(np.clip(g.ph+rng.uniform(-.2,.2),0,14))
        try: altered=Garden(**a)
        except ValueError: invalid+=1; continue
        top=[r['plant_id'] for r in recommend(altered,plants,pipeline,3)['matches']]; valid+=1
        if not top: empty+=1
        else: tops[top[0]]=tops.get(top[0],0)+1
        if base and top and base[0]==top[0]: retained+=1
        exact+=bool(base and base==top); overlap+=len(set(base)&set(top))/len(base) if base else 0
    return {'baseline_top3':base,'trials_requested':trials,'valid_trials':valid,'invalid_geometry_trials':invalid,'top1_retention':retained/valid if valid and base else None,'exact_top3_retention':exact/valid if valid and base else None,'mean_top3_overlap':overlap/valid if valid and base else None,'no_match_rate':empty/valid if valid else None,'top1_counts':tops,'perturbations':'sun ±1h, temperature ±2°C, pH ±0.2, depth ±2cm, capacity ±10%; diameter +/-2cm, water check interval +/-1 day; illustrative ranges'}

def annotate_support(g,plants,pipeline,result,support):
    """Annotate candidates against synthetic feature-space density; never claim real support."""
    x=make_features(g,plants)
    dist=support['reference'].kneighbors(pipeline[:-1].transform(x))[0].mean(axis=1)
    lookup=dict(zip(plants.plant_id,dist))
    for r in result['matches']:
        d=float(lookup[r['plant_id']]); r['training_support_distance']=d
        r['outside_synthetic_support']=bool(d>support['threshold'])
        if r['outside_synthetic_support']: r['warnings'].append('Unusual combination relative to synthetic training examples; real-world support remains unknown.')
    result['training_support_threshold']=float(support['threshold'])
    result['training_support_basis']=support['basis']
    return result
