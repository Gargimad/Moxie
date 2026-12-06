import os
import re
import sqlite3
from urllib.parse import urlparse

from dotenv import load_dotenv
from appwrite.client import Client
from appwrite.id import ID
from appwrite.services.tables_db import TablesDB
from appwrite.query import Query


# ============================================================
# CONFIG
# ============================================================

load_dotenv()

APPWRITE_ENDPOINT = os.getenv("APPWRITE_ENDPOINT")
APPWRITE_PROJECT_ID = os.getenv("APPWRITE_PROJECT_ID")
APPWRITE_API_KEY = os.getenv("APPWRITE_API_KEY")

DATABASE_ID = "moxie"

DB_PATH = "Volunteer.db"


# ============================================================
# APPWRITE SETUP
# ============================================================

client = Client()

client.set_endpoint(APPWRITE_ENDPOINT)
client.set_project(APPWRITE_PROJECT_ID)
client.set_key(APPWRITE_API_KEY)

tables_db = TablesDB(client)


# ============================================================
# SQLITE SETUP
# ============================================================

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()


# ============================================================
# HELPERS
# ============================================================

def sqlite_row(table, id_column, id_value):
    """Get one SQLite row."""

    cursor.execute(
        f"SELECT * FROM {table} WHERE {id_column} = ?",
        (id_value,)
    )

    row = cursor.fetchone()

    if row is None:
        raise ValueError(
            f"Could not find {table} row where "
            f"{id_column} = {id_value}"
        )

    return dict(row)


def clean_data(row):
    """
    Remove None values before sending data to Appwrite.
    """

    return {
        key: value
        for key, value in row.items()
        if value is not None
    }


def valid_url(value):
    """Return True if value looks like a valid URL."""

    if not value:
        return False

    parsed = urlparse(value)

    return (
        parsed.scheme in ("http", "https")
        and bool(parsed.netloc)
    )


def valid_email(value):
    """Basic email validation."""

    if not value:
        return False

    pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

    return re.match(pattern, value) is not None


def already_migrated(table_id, original_id_column, original_id):
    """
    Check whether a row with the original SQLite ID
    already exists in Appwrite.
    """

    try:

        result = tables_db.list_rows(
            DATABASE_ID,
            table_id,
            queries=[
                Query.equal(
                    original_id_column,
                    original_id
                )
            ]
        )

        return len(result.rows) > 0

    except Exception as e:

        print(
            f"   ⚠️ Could not check whether row already exists: {e}"
        )

        # SAFETY:
        # If we cannot verify whether the row exists,
        # don't create a possible duplicate.
        return True


def get_row_id(result):
    """
    Appwrite's current Python SDK returns a Row object.

    Depending on SDK version, the ID may be accessible
    through attributes or dictionary-style data.

    This helper safely extracts the Appwrite row ID.
    """

    # Try attribute access first.
    if hasattr(result, "$id"):
        return getattr(result, "$id")

    # Some SDK versions expose the ID as id.
    if hasattr(result, "id"):
        return result.id

    # Try object data if available.
    if hasattr(result, "data"):

        data = result.data

        if isinstance(data, dict):

            if "$id" in data:
                return data["$id"]

            if "id" in data:
                return data["id"]

    # Last resort.
    return "created successfully"


def migrate_one(
    table_id,
    sqlite_table,
    id_column,
    original_id,
    transform=None
):
    """
    Retry exactly one failed SQLite row.
    """

    print("\n" + "=" * 70)

    print(f"Table: {sqlite_table}")
    print(f"{id_column}: {original_id}")

    print("=" * 70)

    # --------------------------------------------------------
    # Check if it already exists
    # --------------------------------------------------------

    print("🔎 Checking whether this row already exists...")

    if already_migrated(
        table_id,
        id_column,
        original_id
    ):

        print("   ⚠️ Already exists in Appwrite.")
        print("   Skipping to avoid a duplicate.")

        return True

    # --------------------------------------------------------
    # Get SQLite row
    # --------------------------------------------------------

    row = sqlite_row(
        sqlite_table,
        id_column,
        original_id
    )

    # --------------------------------------------------------
    # Transform / sanitize
    # --------------------------------------------------------

    if transform:
        row = transform(row)

    row = clean_data(row)

    print("\n📦 Data being uploaded:")

    for key, value in row.items():

        if key == "code_hash":

            print(f"   {key}: [hidden]")

        else:

            print(f"   {key}: {value!r}")

    # --------------------------------------------------------
    # Upload
    # --------------------------------------------------------

    try:

        result = tables_db.create_row(
            DATABASE_ID,
            table_id,
            ID.unique(),
            row
        )

        row_id = get_row_id(result)

        print("\n   ✅ Successfully migrated!")

        print(
            f"   Appwrite row ID: {row_id}"
        )

        return True

    except Exception as e:

        print("\n   ❌ Migration failed:")
        print(f"   {e}")

        return False


# ============================================================
# TRANSFORM FUNCTIONS
# ============================================================

def fix_volunteer_profile(row):
    """
    Clean integer fields in volunteer_profiles.

    The failed rows contain empty strings ('') in integer
    columns such as graduation_year and hours_goal.

    Empty integer fields are removed.
    """

    # --------------------------------------------------------
    # graduation_year
    # --------------------------------------------------------

    graduation_year = row.get("graduation_year")

    if graduation_year == "" or graduation_year is None:

        row.pop("graduation_year", None)

    else:

        try:

            row["graduation_year"] = int(
                graduation_year
            )

        except (ValueError, TypeError):

            row.pop("graduation_year", None)

    # --------------------------------------------------------
    # hours_goal
    # --------------------------------------------------------

    hours_goal = row.get("hours_goal")

    if hours_goal == "" or hours_goal is None:

        row.pop("hours_goal", None)

    else:

        try:

            row["hours_goal"] = int(
                hours_goal
            )

        except (ValueError, TypeError):

            row.pop("hours_goal", None)

    return row


def fix_organization(row):
    """
    Clean organizations fields.

    orgID 28 has:

        website_link = 'Moxie.com'

    which isn't a valid URL.

    It also has:

        founded_year = ''

    which isn't valid for an integer column.
    """

    # --------------------------------------------------------
    # website_link
    # --------------------------------------------------------

    website = row.get("website_link")

    if website and not valid_url(website):

        print(
            "   ⚠️ Invalid website_link detected."
        )

        print(
            f"   Removing website_link: {website!r}"
        )

        row.pop("website_link", None)

    # --------------------------------------------------------
    # founded_year
    # --------------------------------------------------------

    founded_year = row.get("founded_year")

    if founded_year == "" or founded_year is None:

        print(
            "   ⚠️ Empty founded_year detected."
        )

        print(
            "   Removing founded_year."
        )

        row.pop("founded_year", None)

    else:

        try:

            row["founded_year"] = int(
                founded_year
            )

        except (ValueError, TypeError):

            print(
                "   ⚠️ Invalid founded_year detected."
            )

            print(
                f"   Removing founded_year: {founded_year!r}"
            )

            row.pop("founded_year", None)

    return row


def fix_opportunity(row):
    """
    Clean opportunities fields.

    opportunityID 54 has an invalid contact_email.
    """

    email = row.get("contact_email")

    if email and not valid_email(email):

        print(
            "   ⚠️ Invalid contact_email detected."
        )

        print(
            f"   Removing contact_email: {email!r}"
        )

        row.pop("contact_email", None)

    return row


# ============================================================
# RETRY THE FAILED ROWS
# ============================================================

print("\n")

print("=" * 70)
print("        RETRYING FAILED APPWRITE ROWS")
print("=" * 70)


results = []


# ------------------------------------------------------------
# 1. volunteer_profiles — userID 1
# ------------------------------------------------------------

results.append(
    migrate_one(
        table_id="volunteer_profiles",
        sqlite_table="volunteer_profiles",
        id_column="userID",
        original_id=1,
        transform=fix_volunteer_profile
    )
)


# ------------------------------------------------------------
# 2. volunteer_profiles — userID 3
# ------------------------------------------------------------

results.append(
    migrate_one(
        table_id="volunteer_profiles",
        sqlite_table="volunteer_profiles",
        id_column="userID",
        original_id=3,
        transform=fix_volunteer_profile
    )
)


# ------------------------------------------------------------
# 3. volunteer_profiles — userID 4
# ------------------------------------------------------------

results.append(
    migrate_one(
        table_id="volunteer_profiles",
        sqlite_table="volunteer_profiles",
        id_column="userID",
        original_id=4,
        transform=fix_volunteer_profile
    )
)


# ------------------------------------------------------------
# 4. organizations — orgID 28
# ------------------------------------------------------------

results.append(
    migrate_one(
        table_id="organizations",
        sqlite_table="organizations",
        id_column="orgID",
        original_id=28,
        transform=fix_organization
    )
)


# ------------------------------------------------------------
# 5. opportunities — opportunityID 54
# ------------------------------------------------------------

results.append(
    migrate_one(
        table_id="opportunities",
        sqlite_table="opportunities",
        id_column="opportunityID",
        original_id=54,
        transform=fix_opportunity
    )
)


# ------------------------------------------------------------
# 6. volunteer_activation_codes — userID 3
# ------------------------------------------------------------

results.append(
    migrate_one(
        table_id="volunteer_activation_codes",
        sqlite_table="volunteer_activation_codes",
        id_column="userID",
        original_id=3
    )
)


# ------------------------------------------------------------
# 7. volunteer_activation_codes — userID 4
# ------------------------------------------------------------

results.append(
    migrate_one(
        table_id="volunteer_activation_codes",
        sqlite_table="volunteer_activation_codes",
        id_column="userID",
        original_id=4
    )
)


# ============================================================
# CLOSE SQLITE
# ============================================================

conn.close()


# ============================================================
# SUMMARY
# ============================================================

print("\n")

print("=" * 70)
print("                    RETRY SUMMARY")
print("=" * 70)

successful = sum(results)
failed = len(results) - successful

print(
    f"✅ Successful/skipped safely: {successful}"
)

print(
    f"❌ Still failed:              {failed}"
)

if failed == 0:

    print(
        "\n🎉 All failed rows have now been handled!"
    )

else:

    print(
        "\n⚠️ Some rows still need attention."
    )

print("=" * 70)