-- customer_id identifies an order-specific customer/address record.
-- customer_unique_id identifies the person across orders; it is deliberately not unique here.
select customer_id, customer_unique_id, customer_zip_code_prefix,
    customer_city, customer_state
from {{ ref('stg_customers') }}
