select
    product_id,
    coalesce(nullif(trim(product_category_name),''),'unknown') as product_category_name
from {{ source('raw', 'products') }}
