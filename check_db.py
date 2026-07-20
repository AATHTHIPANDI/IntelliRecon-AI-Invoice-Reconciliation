import sqlite3

conn = sqlite3.connect("reference_data/purchase_orders.db")
cursor = conn.cursor()

cursor.execute("SELECT * FROM purchase_orders")

rows = cursor.fetchall()

print(f"Total Records: {len(rows)}\n")

for row in rows:
    print(row)

conn.close()