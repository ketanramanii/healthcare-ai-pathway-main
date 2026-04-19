import sqlite3

conn = sqlite3.connect('health_reports.db')
cursor = conn.cursor()

print('=' * 50)
print('DATABASE SCHEMA CHECK')
print('=' * 50)

# List all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()

print('\n[ALL TABLES]:')
for table in tables:
    table_name = table[0]
    print(f'\n  TABLE: {table_name}')
    
    # Get column info
    cursor.execute(f'PRAGMA table_info({table_name})')
    columns = cursor.fetchall()
    for col in columns:
        col_name, col_type = col[1], col[2]
        print(f'    ✓ {col_name:25} ({col_type})')

print('\n' + '=' * 50)
print('VERIFICATION')
print('=' * 50)

# Check for document_uploads specifically
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='document_uploads'")
result = cursor.fetchone()
if result:
    print('✓ document_uploads table EXISTS')
else:
    print('✗ document_uploads table MISSING')

# Check for health_reports
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='health_reports'")
result = cursor.fetchone()
if result:
    print('✓ health_reports table EXISTS')
    # Count records
    cursor.execute('SELECT COUNT(*) FROM health_reports')
    count = cursor.fetchone()[0]
    print(f'  - Contains {count} reports')
else:
    print('✗ health_reports table MISSING')

conn.close()
