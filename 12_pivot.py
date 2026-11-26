
import pandas as pd
from olap_db import get_connection

# SQL query to get department-wise billing data
query = """
SELECT department_name, payment_status, bill_amount
FROM vw_admission_details
"""

# Connect to database and fetch data
with get_connection() as connection:
    data = pd.read_sql_query(query, connection)

# Create pivot table
pivot = pd.pivot_table(
    data,
    values='bill_amount',
    index='department_name',
    columns='payment_status',
    aggfunc='sum',
    fill_value=0
)

# Display the result
print("PIVOT: Department-wise Revenue by Payment Status")
print(pivot)
