import sqlite3

conn = sqlite3.connect('stress_forecast.db')
cursor = conn.cursor()

# Drop existing table (this deletes all wearable data, back up if needed)
cursor.execute("DROP TABLE IF EXISTS wearable_data")

# Recreate with user_id column
cursor.execute('''
    CREATE TABLE wearable_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        user_id INTEGER NOT NULL,
        heart_rate REAL,
        activity_level REAL,
        sleep_hours REAL
    )
''')

conn.commit()
conn.close()
print("wearable_data table recreated with user_id column.")
