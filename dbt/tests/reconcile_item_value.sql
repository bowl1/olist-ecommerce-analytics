-- A JOIN must neither duplicate nor lose item rows or money.
with source_totals as (
    select count(*) as n, coalesce(sum(price),0) as amount from {{ ref('stg_order_items') }}
), fact_totals as (
    select count(*) as n, coalesce(sum(item_value_brl),0) as amount from {{ ref('fct_order_items') }}
)
select s.n as source_count, f.n as fact_count
from source_totals s cross join fact_totals f
where s.n <> f.n or s.amount <> f.amount
