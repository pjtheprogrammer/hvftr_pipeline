import pandas as pd
import psycopg2 as pg2
import snowflake.connector
from datetime import datetime as dt
from zoneinfo import ZoneInfo

pg_conn = pg2.connect(host = 'localhost', database = 'hvftr', user = 'postgres', password = 'vincent23')

SNOWFLAKE = {
    'user':'PEGIPJ',
    'password':'frtWywS8fzWvxa2',
    'account':'FELKKKR-KC20699',
    'warehouse':'BANKING_WH',
    'database':'HVFTR_PIPELINE',
    'schema':'OPERATIONAL'
}

def extract_from_postgres():

    users_df = pd.read_sql('SELECT * FROM OPERATIONAL.USERS;', pg_conn)
    trx_df = pd.read_sql('SELECT * FROM OPERATIONAL.TRANSACTIONS;', pg_conn) 

    pg_conn.close()

    users_df.columns = [col.upper() for col in users_df.columns]
    trx_df.columns = [col.upper() for col in trx_df.columns]

    users_df['USER_ID'] = users_df['USER_ID'].astype(str)
    trx_df['USER_ID'] = trx_df['USER_ID'].astype(str)
    trx_df['TRANSACTION_ID'] = trx_df['TRANSACTION_ID'].astype(str)

    now_in_utc = dt.now(ZoneInfo('UTC'))
    now_ntz = now_in_utc.replace(tzinfo = None)

    users_df['SYNCED_AT'] = now_ntz
    trx_df['SYNCED_AT'] = now_ntz

    return users_df, trx_df

def load_to_snowflake(users_table:pd.DataFrame, trx_table:pd.DataFrame):
    ctx = snowflake.connector.connect(
        user = SNOWFLAKE['user'],
        password = SNOWFLAKE['password'],
        account = SNOWFLAKE['account'],
        warehouse = SNOWFLAKE['warehouse'],
        database = SNOWFLAKE['database'],
        schema = SNOWFLAKE['schema']
    )
    cursor = ctx.cursor()

    cursor.execute('USE DATABASE HVFTR_PIPELINE;')
    cursor.execute('USE SCHEMA OPERATIONAL;')

    try:
        print('Loading users table...')

        cursor.execute(
            'CREATE OR REPLACE TABLE USERS(' \
                'USER_ID VARCHAR,' \
                'FIRST_NAME VARCHAR,' \
                'LAST_NAME VARCHAR,' \
                'COUNTRY VARCHAR,' \
                'ACCOUNT_CREATED_AT TIMESTAMP_NTZ,' \
                'RISK_SCORE INT,' \
                'SYNCED_AT TIMESTAMP_NTZ'\
            ');' 
        )

        users_table['ACCOUNT_CREATED_AT'] = users_table['ACCOUNT_CREATED_AT'].dt.strftime('%Y-%m-%d %H:%M:%S')
        users_table['SYNCED_AT'] = users_table['SYNCED_AT'].dt.strftime('%Y-%m-%d %H:%M:%S')
        users_tuple = [tuple(x) for x in users_table.to_numpy()]
        cursor.executemany(
            'INSERT INTO OPERATIONAL.USERS VALUES(%s, %s, %s, %s, %s, %s, %s)', users_tuple)
        print(f'Loaded {len(users_tuple)} rows into users table')

        print('Loading transactions table...')

        cursor.execute(
            'CREATE OR REPLACE TABLE TRANSACTIONS(' \
                'TRANSACTION_ID VARCHAR,' \
                'USER_ID VARCHAR,' \
                'AMOUNT NUMBER(15,2),' \
                'TRANSACTION_TYPE VARCHAR,' \
                'STATUS VARCHAR,' \
                'CREATED_AT TIMESTAMP_NTZ,' \
                'SYNCED_AT TIMESTAMP_NTZ' \
            ');'
        )

        trx_table['CREATED_AT'] = trx_table['CREATED_AT'].dt.strftime('%Y-%m-%d %H:%M:%S')
        trx_table['SYNCED_AT'] = trx_table['SYNCED_AT'].dt.strftime('%Y-%m-%d %H:%M:%S')
        trx_tuple = [tuple(x) for x in trx_table.to_numpy()]
        cursor.executemany(
            'INSERT INTO TRANSACTIONS VALUES(%s, %s, %s, %s, %s, %s, %s)', trx_tuple)
        print(f'Loaded {len(trx_tuple)} rows into transactions table')

    finally:
        cursor.close()
        ctx.close()

if __name__ == '__main__':
    users_table, trx_table = extract_from_postgres()
    print(f'Extracted {len(users_table)} users and {len(trx_table)} transactions from postgres')
    load_to_snowflake(users_table, trx_table)
    print('ELT migration completed successfully')