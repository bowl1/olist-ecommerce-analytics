-- Run against the same snapshot used by Power BI, without report filters.
-- Compare with Power BI cards before configuring slicers or visuals.
select count(*) as orders,
    coalesce(count_if(order_status='delivered'),0) as delivered_orders,
    count(is_late) as eligible_delivery_orders,
    coalesce(count_if(is_late),0) as late_orders,
    count_if(is_late)/nullif(count(is_late),0) as late_rate,
    avg(delivery_days) as average_delivery_days
from ECOMMERCE.MARTS.FCT_ORDER_DELIVERY;

select sum(item_value_brl) as delivered_item_value_brl,
    sum(freight_value_brl) as delivered_freight_brl,
    sum(freight_value_brl)/nullif(sum(item_value_brl),0) as freight_to_item_ratio
from ECOMMERCE.MARTS.FCT_ORDER_ITEMS
where order_status='delivered';

-- 3. Date sample: compare with the report after choosing 2018-01-15 in the Purchase Date slicer
--    (Overview cards) or hovering 15 Jan on the daily line charts.
select purchase_date_key,
    count(*) as orders,
    count(is_late) as eligible_delivery_orders,
    coalesce(count_if(is_late),0) as late_orders,
    count_if(is_late)/nullif(count(is_late),0) as late_rate,
    avg(delivery_days) as average_delivery_days
from ECOMMERCE.MARTS.FCT_ORDER_DELIVERY
where purchase_date_key = '2018-01-15'::date
group by 1;

select purchase_date_key,
    sum(item_value_brl) as delivered_item_value_brl,
    sum(freight_value_brl) as delivered_freight_brl
from ECOMMERCE.MARTS.FCT_ORDER_ITEMS
where order_status='delivered' and purchase_date_key = '2018-01-15'::date
group by 1;

-- 4. Seller sample: count each distinct order once per seller.
--    Compare with the matching row on the Seller Performance page.
with seller_orders as (
    select distinct seller_id, order_id
    from ECOMMERCE.MARTS.FCT_ORDER_ITEMS
    where seller_id = 'ef990a83bbea832f36ebe81376335aa8'
)
select so.seller_id,
    count(*) as seller_orders,
    count(d.is_late) as seller_eligible_delivery_orders,
    coalesce(count_if(d.is_late),0) as seller_late_orders,
    count_if(d.is_late)/nullif(count(d.is_late),0) as seller_late_rate
from seller_orders so
join ECOMMERCE.MARTS.FCT_ORDER_DELIVERY d on so.order_id = d.order_id
group by 1;
