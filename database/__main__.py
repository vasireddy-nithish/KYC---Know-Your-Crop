"""Initialize and inspect the local KYC MySQL database."""
import argparse
import json
import sys
from database import store


def initialize():
    import pandas as pd
    from kyc_core import DATA, load_catalogue
    from field_crop.train import DATA as FIELD_DATA, FEATURES
    # Check and prepare data before any database writes.
    plants = store.catalogue_records(load_catalogue())
    field = pd.read_csv(FIELD_DATA)
    columns = FEATURES + ['label']
    if field[columns].isna().any().any():
        raise ValueError('Field dataset contains missing data.')
    plant_rows = [(p['plant_id'], i, p['common_name'],p['scientific_name'],p['category'],p['confidence'],store.dumps(p)) for i,p in enumerate(plants,1)]
    field_rows = [(i,*map(float,row[:-1]),str(row[-1])) for i,row in enumerate(field[columns].itertuples(index=False,name=None),1)]
    metadata = [('garden',store.digest(DATA),len(plants)),('field',store.digest(FIELD_DATA),len(field))]
    # MySQL DDL commits implicitly; execute separately from the transactional seed.
    with store.transaction() as cur:
        for statement in (store.ROOT/'database/schema.sql').read_text(encoding='utf-8').split(';'):
            if statement.strip(): cur.execute(statement)
    # This replaces ONLY reference tables; history is deliberately preserved.
    with store.transaction() as cur:
        cur.execute('DELETE FROM plants')
        cur.execute('DELETE FROM field_crop_samples')
        cur.execute('DELETE FROM dataset_imports WHERE dataset_name IN (%s,%s)',('garden','field'))
        cur.executemany('INSERT INTO plants (plant_id,catalogue_order,common_name,scientific_name,category,confidence,attributes) VALUES (%s,%s,%s,%s,%s,%s,%s)',plant_rows)
        cur.executemany('INSERT INTO field_crop_samples (sample_id,nitrogen,phosphorus,potassium,temperature,humidity,ph,rainfall,crop_label) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',field_rows)
        cur.executemany('INSERT INTO dataset_imports (dataset_name,source_sha256,row_count) VALUES (%s,%s,%s)',metadata)
    return store.health()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['init','status','history-count'])
    args=parser.parse_args()
    try:
        if args.command=='init': result=initialize()
        elif args.command=='status': result=store.health()
        else:
            with store.transaction() as cur:
                cur.execute('SELECT module_name,action_name,COUNT(*) FROM prediction_history GROUP BY module_name,action_name')
                result=[{'module':m,'action':a,'count':n} for m,a,n in cur.fetchall()]
        print(json.dumps(result,indent=2))
    except (store.DatabaseError, ValueError) as exc:
        print(f'Database setup failed: {exc}',file=sys.stderr)
        return 1
    return 0

if __name__=='__main__': sys.exit(main())
