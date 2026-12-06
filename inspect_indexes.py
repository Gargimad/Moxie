import sqlite3


DB_PATH = "Volunteer.db"


conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()


print("=" * 80)
print("                    SQLITE INDEX INSPECTION")
print("=" * 80)


# Get all tables
cursor.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
      AND name NOT LIKE 'sqlite_%'
    ORDER BY name
""")

tables = [row[0] for row in cursor.fetchall()]


for table in tables:

    print("\n" + "-" * 80)
    print(f"TABLE: {table}")
    print("-" * 80)

    # Get indexes for this table
    cursor.execute("""
        SELECT
            name,
            sql
        FROM sqlite_master
        WHERE type = 'index'
          AND tbl_name = ?
        ORDER BY name
    """, (table,))

    indexes = cursor.fetchall()

    if not indexes:
        print("   No explicit indexes")
        continue

    for index_name, sql in indexes:

        print(f"\n   INDEX: {index_name}")

        if sql:
            print(f"   SQL:   {sql}")
        else:
            print("   SQL:   [auto-generated index]")

        # Get indexed columns
        cursor.execute(
            f'PRAGMA index_info("{index_name}")'
        )

        columns = cursor.fetchall()

        for seq, column_id, column_name in columns:
            print(
                f"      column {seq}: {column_name}"
            )


print("\n" + "=" * 80)
print("                    END INSPECTION")
print("=" * 80)


conn.close()