select
    transaction_id,
    user_id,
    amount,
    transaction_type,
    status,
    created_at,
    synced_at
from {{source('hvftr', 'raw_transactions')}}