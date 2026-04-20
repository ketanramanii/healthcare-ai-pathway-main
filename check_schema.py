import sqlite3

conn = sqlite3.connect('health_reports.db')
cursor = conn.cursor()

# Check tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print('[TABLES CREATED]')
for table in tables:
    print(f'  ✓ {table[0]}')

# Check document_uploads columns
print()
print('[document_uploads SCHEMA]')
cursor.execute('PRAGMA table_info(document_uploads)')
cols = cursor.fetchall()
if cols:
    for col in cols:
        print(f'  ✓ {col[1]} ({col[2]})')
else:
    print('  ✗ Table not found - will be created on first initialization')

conn.close()
