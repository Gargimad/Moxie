import sqlite3

DATABASE = "Volunteer.db"

conn = sqlite3.connect(DATABASE)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()


def show(table, where, params):
    print("\n" + "=" * 70)
    print(f"TABLE: {table}")
    print("=" * 70)

    cursor.execute(
        f"SELECT * FROM {table} WHERE {where}",
        params
    )

    rows = cursor.fetchall()

    if not rows:
        print("No matching rows found.")
        return

    for row in rows:
        print(dict(row))


# 1. Volunteer profiles with problematic graduation years
show(
    "volunteer_profiles",
    """
    graduation_year IS NOT NULL
    AND (
        typeof(graduation_year) != 'integer'
        OR graduation_year < 1900
        OR graduation_year > 2200
    )
    """,
    ()
)


# 2. Organizations with potentially invalid website links
show(
    "organizations",
    """
    website_link IS NOT NULL
    AND website_link != ''
    """,
    ()
)


# 3. Opportunities with contact emails
show(
    "opportunities",
    """
    contact_email IS NOT NULL
    AND contact_email != ''
    """,
    ()
)


# 4. Activation codes
show(
    "volunteer_activation_codes",
    "1 = 1",
    ()
)


conn.close()