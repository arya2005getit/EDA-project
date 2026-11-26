
import pandas as pd
from olap_db import get_connection

# SQL query to select patients based on multiple conditions
query = """
SELECT *
FROM vw_admission_details
WHERE city_name = 'Mumbai'
AND department_name = 'Cardiology'
AND payment_status = 'Paid'
"""

# Connect to database and fetch data
with get_connection() as connection:
    data = pd.read_sql_query(query, connection)

# Display the result
print("DICE: Mumbai Cardiology Patients with Paid Bills")
print(data.to_string(index=False))
