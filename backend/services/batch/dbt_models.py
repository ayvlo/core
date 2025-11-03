"""dbt models for data transformations."""
# This directory structure would be in dbt/models/
# This file shows example dbt model definitions

# Example: dbt/models/staging/stg_customers.sql
"""
{{ config(materialized='view') }}

SELECT
    id,
    name,
    email,
    created_at,
    updated_at
FROM {{ source('raw', 'customers') }}
WHERE created_at >= '2024-01-01'
"""

# Example: dbt/models/intermediate/int_customer_orders.sql
"""
{{ config(materialized='table') }}

SELECT
    c.id as customer_id,
    c.name as customer_name,
    COUNT(o.id) as order_count,
    SUM(o.amount) as total_spent
FROM {{ ref('staging', 'stg_customers') }} c
LEFT JOIN {{ ref('staging', 'stg_orders') }} o
    ON c.id = o.customer_id
GROUP BY c.id, c.name
"""

# Example: dbt/models/marts/dim_customer.sql
"""
{{ config(materialized='table') }}

SELECT
    customer_id,
    customer_name,
    order_count,
    total_spent,
    CASE
        WHEN total_spent > 1000 THEN 'VIP'
        WHEN total_spent > 500 THEN 'Regular'
        ELSE 'New'
    END as customer_segment
FROM {{ ref('intermediate', 'int_customer_orders') }}
"""

# Example: dbt/models/sources.yml (schema file)
"""
version: 2

sources:
  - name: raw
    description: Raw data from source systems
    tables:
      - name: customers
        description: Customer data from source database
        columns:
          - name: id
            description: Customer ID
          - name: name
            description: Customer name
          - name: email
            description: Customer email
      - name: orders
        description: Order data from source database
"""

# Example: dbt/models/dbt_project.yml
"""
name: 'data_ingestion'
version: '1.0.0'
config-version: 2

profile: 'data_ingestion'

model-paths: ["models"]
analysis-paths: ["analyses"]
test-paths: ["tests"]
seed-paths: ["seeds"]
macro-paths: ["macros"]

target-path: "target"
clean-targets:
  - "target"
  - "dbt_packages"

models:
  data_ingestion:
    staging:
      +materialized: view
    intermediate:
      +materialized: table
    marts:
      +materialized: table
"""

