import sqlite3

# Load schema from schema.sql
with open("schema.sql", "r") as f:
    schema = f.read()

# Connect to database
conn = sqlite3.connect("commodities.db")
cursor = conn.cursor()

# Execute schema
cursor.executescript(schema)

conn.commit()
conn.close()

print("✅ Database initialized successfully!")
