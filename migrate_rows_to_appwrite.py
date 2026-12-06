import os
import sqlite3
from dotenv import load_dotenv

from appwrite.client import Client
from appwrite.services.tables_db import TablesDB
from appwrite.id import ID


# ============================================================
# ENVIRONMENT
# ============================================================

load_dotenv()

APPWRITE_ENDPOINT = os.getenv("APPWRITE_ENDPOINT")
APPWRITE_PROJECT_ID = os.getenv("APPWRITE_PROJECT_ID")
APPWRITE_API_KEY = os.getenv("APPWRITE_API_KEY")

if not APPWRITE_ENDPOINT:
    raise ValueError("APPWRITE_ENDPOINT is missing from .env")

if not APPWRITE_PROJECT_ID:
    raise ValueError("APPWRITE_PROJECT_ID is missing from .env")

if not APPWRITE_API_KEY:
    raise ValueError("APPWRITE_API_KEY is missing from .env")


# ============================================================
# CONFIGURATION
# ============================================================

DATABASE_ID = "moxie"

# Change this ONLY if Volunteer.db is somewhere else.
SQLITE_DATABASE = "Volunteer.db"


# ============================================================
# APPWRITE CONNECTION
# ============================================================

client = Client()

client.set_endpoint(APPWRITE_ENDPOINT)
client.set_project(APPWRITE_PROJECT_ID)
client.set_key(APPWRITE_API_KEY)

tables_db = TablesDB(client)


# ============================================================
# TABLES TO MIGRATE
# ============================================================

TABLES = [
    "users",
    "volunteer_profiles",
    "organizations",
    "org_members",
    "opportunities",
    "event_signups",
    "notifications",
    "opportunity_invitations",
    "bookmarks",
    "career_clusters",
    "opportunity_clusters",
    "organization_clusters",
    "volunteer_match",
    "org_volunteer_notes",
    "org_volunteer_flags",
    "announcements",
    "user_org_colors",
    "volunteer_activation_codes",
]


# ============================================================
# COLUMNS THAT MUST NOT BE MIGRATED
# ============================================================

# Appwrite Auth will manage passwords.
SKIP_COLUMNS = {
    "users": {
        "password",
    }
}


# ============================================================
# SQLITE HELPERS
# ============================================================

def get_sqlite_tables(connection):
    """
    Return all actual SQLite table names.
    """

    cursor = connection.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name NOT LIKE 'sqlite_%'
        ORDER BY name
    """)

    return [row[0] for row in cursor.fetchall()]


def get_sqlite_columns(connection, table_name):
    """
    Return SQLite column names for a table.
    """

    cursor = connection.execute(
        f'PRAGMA table_info("{table_name}")'
    )

    return [row[1] for row in cursor.fetchall()]


def get_sqlite_rows(connection, table_name):
    """
    Return all rows from a SQLite table as dictionaries.
    """

    connection.row_factory = sqlite3.Row

    cursor = connection.execute(
        f'SELECT * FROM "{table_name}"'
    )

    return [dict(row) for row in cursor.fetchall()]


# ============================================================
# APPWRITE HELPERS
# ============================================================

def get_appwrite_columns(table_id):
    """
    Return the columns currently present in Appwrite.
    """

    response = tables_db.list_columns(
        database_id=DATABASE_ID,
        table_id=table_id
    )

    return {
        column.key
        for column in response.columns
    }


def clean_value(value):
    """
    Convert SQLite values into values suitable for Appwrite.
    """

    if value is None:
        return None

    # SQLite booleans are normally stored as integers.
    # Leave integers as integers.
    if isinstance(value, bool):
        return int(value)

    return value


# ============================================================
# MIGRATE ONE TABLE
# ============================================================

def migrate_table(connection, table_id):
    print("\n")
    print("=" * 70)
    print(f"MIGRATING TABLE: {table_id}")
    print("=" * 70)

    # --------------------------------------------------------
    # Check SQLite table
    # --------------------------------------------------------

    sqlite_tables = get_sqlite_tables(connection)

    if table_id not in sqlite_tables:
        print(f"⚠️ SQLite table does not exist: {table_id}")
        return 0, 0

    # --------------------------------------------------------
    # Get SQLite columns
    # --------------------------------------------------------

    sqlite_columns = get_sqlite_columns(
        connection,
        table_id
    )

    print(f"SQLite columns: {len(sqlite_columns)}")

    # --------------------------------------------------------
    # Get Appwrite columns
    # --------------------------------------------------------

    appwrite_columns = get_appwrite_columns(
        table_id
    )

    print(f"Appwrite columns: {len(appwrite_columns)}")

    # --------------------------------------------------------
    # Determine columns we can copy
    # --------------------------------------------------------

    columns_to_copy = []

    skipped_columns = []

    for column in sqlite_columns:

        if column in SKIP_COLUMNS.get(table_id, set()):
            skipped_columns.append(
                f"{column} (intentionally skipped)"
            )
            continue

        if column in appwrite_columns:
            columns_to_copy.append(column)
        else:
            skipped_columns.append(
                f"{column} (not in Appwrite)"
            )

    print("\nColumns being copied:")

    for column in columns_to_copy:
        print(f"   ✅ {column}")

    if skipped_columns:
        print("\nColumns skipped:")

        for column in skipped_columns:
            print(f"   ⚠️ {column}")

    # --------------------------------------------------------
    # Get SQLite rows
    # --------------------------------------------------------

    rows = get_sqlite_rows(
        connection,
        table_id
    )

    print(f"\nSQLite rows found: {len(rows)}")

    if not rows:
        print("   Nothing to migrate.")
        return 0, 0

    # --------------------------------------------------------
    # Insert rows
    # --------------------------------------------------------

    migrated = 0
    failed = 0

    for row_number, sqlite_row in enumerate(rows, start=1):

        try:

            # --------------------------------------------
            # Build Appwrite row data
            # --------------------------------------------

            data = {}

            for column in columns_to_copy:

                value = clean_value(
                    sqlite_row.get(column)
                )

                # Appwrite does not need fields whose
                # SQLite value is NULL.
                if value is not None:
                    data[column] = value

            # --------------------------------------------
            # Create a unique Appwrite row ID
            # --------------------------------------------

            row_id = ID.unique()

            tables_db.create_row(
                database_id=DATABASE_ID,
                table_id=table_id,
                row_id=row_id,
                data=data
            )

            migrated += 1

            print(
                f"   ✅ Row {row_number}/{len(rows)} migrated"
            )

        except Exception as e:

            failed += 1

            print(
                f"   ❌ Row {row_number}/{len(rows)} FAILED"
            )

            print(
                f"      Error: {e}"
            )

            # Continue instead of destroying the whole migration.
            continue

    print("\n------------------------------------------------------------")
    print(f"Rows migrated: {migrated}")
    print(f"Rows failed:   {failed}")
    print("------------------------------------------------------------")

    return migrated, failed


# ============================================================
# MAIN MIGRATION
# ============================================================

def main():

    print("=" * 70)
    print("MOXIE SQLITE → APPWRITE ROW MIGRATION")
    print("=" * 70)

    print(f"\nSQLite database: {SQLITE_DATABASE}")
    print(f"Appwrite database: {DATABASE_ID}")
    print(f"Project: {APPWRITE_PROJECT_ID}")

    # --------------------------------------------------------
    # Verify SQLite database exists
    # --------------------------------------------------------

    if not os.path.exists(SQLITE_DATABASE):

        raise FileNotFoundError(
            f"\nCould not find SQLite database:\n"
            f"{os.path.abspath(SQLITE_DATABASE)}\n\n"
            f"Put Volunteer.db in the same folder as this script "
            f"or update SQLITE_DATABASE at the top of the file."
        )

    # --------------------------------------------------------
    # Connect to SQLite
    # --------------------------------------------------------

    print("\nConnecting to SQLite...")

    connection = sqlite3.connect(
        SQLITE_DATABASE
    )

    print("✅ SQLite connected")

    # --------------------------------------------------------
    # Verify SQLite tables
    # --------------------------------------------------------

    sqlite_tables = get_sqlite_tables(
        connection
    )

    print("\nSQLite tables found:")

    for table in sqlite_tables:
        print(f"   • {table}")

    # --------------------------------------------------------
    # Migrate each table
    # --------------------------------------------------------

    total_migrated = 0
    total_failed = 0

    for table_id in TABLES:

        migrated, failed = migrate_table(
            connection,
            table_id
        )

        total_migrated += migrated
        total_failed += failed

    # --------------------------------------------------------
    # Close SQLite
    # --------------------------------------------------------

    connection.close()

    # --------------------------------------------------------
    # Final summary
    # --------------------------------------------------------

    print("\n")
    print("=" * 70)
    print("🎉 ROW MIGRATION FINISHED")
    print("=" * 70)

    print(f"\nTotal rows migrated: {total_migrated}")
    print(f"Total rows failed:   {total_failed}")

    print("\nIMPORTANT:")
    print("• Volunteer.db was NOT modified.")
    print("• SQLite passwords were NOT migrated.")
    print("• Appwrite Auth will manage user passwords.")
    print("• Appwrite generated new row IDs.")
    print("• Original SQLite IDs remain in their original ID columns.")

    if total_failed == 0:
        print("\n✅ All rows migrated successfully!")
    else:
        print(
            "\n⚠️ Some rows failed. "
            "Review the errors above before continuing."
        )


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    main()