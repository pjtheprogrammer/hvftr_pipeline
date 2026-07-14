select --consider upgrading this to use a CTE 
    t.transaction_id||'_'||t.user_id as velocity_id,
    t.transaction_id,
    t.user_id,
    u.country,
    case 
        when u.risk_score >= 80 then 'Tier 1(Critical)'
        when u.risk_score between 40 and 79 then 'Tier 2(Medium)'
        when u.risk_score < 40 then 'Tier 3(Low)'
    end as risk_tier,
    t.amount,
    t.transaction_type,
    coalesce(datediff(second, lag(t.created_at) over (partition by u.user_id order by t.created_at), t.created_at), 99999) as seconds_since_last_tx,
    sum(t.amount) over (partition by u.user_id order by t.created_at range between interval '7 days' preceding and current row) as rolling_7d_volume,
    case 
        when coalesce(datediff(second, lag(t.created_at) over (partition by u.user_id order by t.created_at), t.created_at), 99999) <= 10
        and transaction_type = 'withdrawal' then true
        else false
    end as is_velocity_burst,
    t.created_at,
    t.synced_at
from {{ref('stg_transactions')}} t 
inner join {{ref('stg_users')}} u on t.user_id = u.user_id