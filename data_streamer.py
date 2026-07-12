import psycopg2 as pg2
import uuid
import numpy as np
import faker as fk
from datetime import datetime as dt, timedelta
import random

conn = pg2.connect(host = 'localhost', database = 'hvftr', user = 'postgres', password = 'vincent23')
cursor = conn.cursor()

faker = fk.Faker()

def seed_users(num_users = 200):
    countries = ['NGA', 'USA', 'GBR', 'CAN', 'DEU', 'ZAF']
    #user_ids = []

    for _ in range(num_users):
        user_id = str(uuid.uuid4())
        #user_ids.append(user_id)
        first_name = faker.first_name()
        last_name = faker.last_name()
        country = np.random.choice(countries)
        created = dt.now() - timedelta(days = np.random.randint(31, 151))
        risk = np.random.randint(10, 90)

        cursor.execute('INSERT INTO OPERATIONAL.USERS VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING;', (user_id, first_name, last_name, country, created, risk))
        conn.commit()
    
    #return user_ids

def generate_transactions(num_trx = 2000):

    transaction_type = ['deposit', 'withdrawal', 'transfer']
    transaction_status = ['approved', 'approved', 'approved', 'declined', 'flagged']

    cursor.execute('SELECT user_id, account_created_at FROM OPERATIONAL.USERS;')
    users = cursor.fetchall()

    for _ in range(num_trx):
        trx_id = str(uuid.uuid4())

        user_id, account_created_at = random.choice(users)
        time_diff = dt.now() - account_created_at
        total_seconds = int(time_diff.total_seconds())

        if total_seconds > 180:
            trx_created = account_created_at + timedelta(seconds = np.random.randint(180, total_seconds))
        else:
            trx_created = account_created_at + timedelta(seconds = 180)
            
        amount = round(np.random.uniform(low = 5.0, high = 15000.0),2)
        trx_type = np.random.choice(transaction_type)
        trx_status = np.random.choice(transaction_status)

        cursor.execute('INSERT INTO OPERATIONAL.TRANSACTIONS VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING;', (trx_id, user_id, amount, trx_type, trx_status, trx_created))
        conn.commit()

if __name__ == '__main__':
    print('Seeding users')
    seed_users(14000)
    print(f'Users seeded. Generating 52,000 transactions')
    generate_transactions(52000) #generate 14k transactions
    print('operational database populated successfully')
    cursor.close()
    conn.close()
    
