import sqlite3

# Connect to the database
conn = sqlite3.connect('instance/ai_code_reviewer.db')
cursor = conn.cursor()

# Get the schema for the users table
cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='users';")
result = cursor.fetchone()

if result:
    print("Current users table schema:")
    print(result[0])
else:
    print("Users table does not exist")

# Get all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()
print("\n\nAll tables in database:")
for table in tables:
    print(f"  - {table[0]}")

conn.close()
