select 
    user_id,
    first_name,
    last_name,
    country,
    account_created_at,
    risk_score
from {{source('hvftr', 'raw_users')}}