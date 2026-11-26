
import pandas as pd
from olap_db import get_connection

# SQL query to select patients from Mumbai
query = """
SELECT *
FROM vw_admission_details
WHERE city_name = 'Mumbai'
"""

# Connect to database and fetch data
with get_connection() as connection:
    data = pd.read_sql_query(query, connection)

# Display the result
print("SLICE: Mumbai Patients")
print(data.to_string(index=False))
