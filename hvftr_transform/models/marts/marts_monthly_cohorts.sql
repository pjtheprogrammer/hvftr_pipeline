with first_and_last_transactions as (
select
    user_id,
    min(created_at) as first_tx_at,
    max(created_at) as last_tx_at,
    count(transaction_id) as total_transactions,
    sum(amount) as lifetime_volume
from {{ref('stg_transactions')}}
group by user_id
)

select 
    u.user_id,
    ft.first_tx_at,
    ft.last_tx_at,
    datediff(day, u.account_created_at, ft.first_tx_at) as days_to_first_tx,
    datediff(day, ft.first_tx_at, ft.last_tx_at) as active_lifespan_days,
    date_trunc('month', u.account_created_at) as cohort_month,
    ft.total_transactions,
    ft.lifetime_volume
from {{ref('stg_users')}} u
left join first_and_last_transactions ft on u.user_id = ft.user_id