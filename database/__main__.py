"""Initialize, migrate and inspect a local KYC MySQL database."""
import argparse
import json
import sys

from database import store
from database.migrate import apply, lock_database, migrate


def initialize():
    import pandas as pd

    from field_crop.train import DATA as FIELD_DATA, FEATURES
    from kyc_core import DATA, load_catalogue

    plants = store.catalogue_records(load_catalogue())
    field = pd.read_csv(FIELD_DATA)
    columns = [*FEATURES, 'label']
    if field[columns].isna().any().any():
        raise ValueError('Field dataset contains missing values.')
    plant_rows = [
        (item['plant_id'], index, item['common_name'], item['scientific_name'],
         item['category'], item['confidence'], store.dumps(item))
        for index, item in enumerate(plants, 1)
    ]
    field_rows = [
        (index, *map(float, row[:-1]), str(row[-1]))
        for index, row in enumerate(field[columns].itertuples(index=False, name=None), 1)
    ]
    seeds = (
        ('garden', 'plants', DATA, plant_rows,
         'INSERT INTO plants (plant_id,catalogue_order,common_name,scientific_name,category,confidence,attributes) '
         'VALUES (%s,%s,%s,%s,%s,%s,%s)'),
        ('field', 'field_crop_samples', FIELD_DATA, field_rows,
         'INSERT INTO field_crop_samples (sample_id,nitrogen,phosphorus,potassium,temperature,humidity,ph,rainfall,crop_label) '
         'VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)'),
    )
    with store.transaction() as cur:
        lock_database(cur)
        apply(cur)
        imports = []
        for name, table, source, rows, sql in seeds:
            cur.execute(f'SELECT COUNT(*) FROM {table}')
            stored_count = cur.fetchone()[0]
            cur.execute('SELECT source_sha256, row_count FROM dataset_imports WHERE dataset_name=%s', (name,))
            recorded_import = cur.fetchone()
            fingerprint = store.digest(source)
            if stored_count == 0 and recorded_import is None:
                cur.executemany(sql, rows)
                imports.append((name, fingerprint, len(rows)))
            elif stored_count != len(rows) or recorded_import != (fingerprint, len(rows)):
                raise store.DatabaseError(
                    f'The existing {name} reference data differs from the source CSV; no rows were replaced.',
                    'dataset_mismatch',
                )
        if imports:
            cur.executemany(
                'INSERT INTO dataset_imports (dataset_name,source_sha256,row_count) VALUES (%s,%s,%s)',
                imports,
            )
    return store.health()


def history_counts():
    with store.transaction() as cur:
        cur.execute('SELECT module_name,action_name,COUNT(*) FROM prediction_history GROUP BY module_name,action_name')
        return [{'module': module, 'action': action, 'count': count} for module, action, count in cur.fetchall()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for command in ('init', 'migrate', 'status', 'history-count'):
        commands.add_parser(command)
    commands.add_parser('promote-admin', help='Assign the administrator role to an existing account.').add_argument('email')
    args = parser.parse_args()
    try:
        if args.command == 'promote-admin':
            from database.accounts import promote_admin
            result = promote_admin(args.email)
        else:
            methods = {'init': initialize, 'migrate': migrate, 'status': store.health, 'history-count': history_counts}
            result = methods[args.command]()
        print(json.dumps(result, indent=2))
    except (store.DatabaseError, store.RecordError, ValueError) as exc:
        print(f'Database setup failed: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
