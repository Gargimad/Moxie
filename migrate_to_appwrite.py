import os
from dotenv import load_dotenv

from appwrite.client import Client
from appwrite.services.tables_db import TablesDB
from google.auth import default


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
# APPWRITE CONNECTION
# ============================================================

client = Client()

client.set_endpoint(APPWRITE_ENDPOINT)
client.set_project(APPWRITE_PROJECT_ID)
client.set_key(APPWRITE_API_KEY)

tables_db = TablesDB(client)


# ============================================================
# EXISTING DATABASE
# ============================================================

DATABASE_ID = "moxie"


# ============================================================
# SQLITE → APPWRITE COLUMN MAP
# ============================================================
#
# We are intentionally keeping the original column names.
#
# SQLite INTEGER  → Appwrite integer
# SQLite REAL     → Appwrite float
# SQLite TEXT     → Appwrite varchar/text
#
# IMPORTANT:
# users.password is intentionally NOT included.
# Appwrite Auth will manage passwords.
#
# ============================================================

TABLE_COLUMNS = {

    # --------------------------------------------------------
    # USERS
    # --------------------------------------------------------

    "users": [
        {
            "key": "userID",
            "type": "integer",
            "required": True,
        },
        {
            "key": "email",
            "type": "email",
            "required": True,
        },
        {
            "key": "role",
            "type": "varchar",
            "size": 50,
            "required": True,
        },
        {
            "key": "email_verified",
            "type": "integer",
            "required": False,
            "default": 0,
        },
        {
            "key": "mfa_enabled",
            "type": "integer",
            "required": False,
            "default": 1,
        },
        {
            "key": "created_at",
            "type": "varchar",
            "size": 50,
            "required": False,
        },
    ],


    # --------------------------------------------------------
    # VOLUNTEER PROFILES
    # --------------------------------------------------------

    "volunteer_profiles": [
        {"key": "userID", "type": "integer", "required": True},
        {"key": "first_name", "type": "varchar", "size": 255},
        {"key": "last_name", "type": "varchar", "size": 255},
        {"key": "country", "type": "varchar", "size": 255},
        {"key": "zipcode", "type": "varchar", "size": 50},
        {"key": "dob", "type": "varchar", "size": 50},
        {"key": "gender", "type": "varchar", "size": 100},
        {"key": "skills", "type": "text"},
        {"key": "phone", "type": "varchar", "size": 50},
        {"key": "city", "type": "varchar", "size": 255},
        {
            "key": "state",
            "type": "varchar",
            "size": 50,
            "default": "GA",
        },
        {"key": "high_school", "type": "varchar", "size": 255},
        {"key": "grade_level", "type": "varchar", "size": 100},
        {"key": "graduation_year", "type": "integer"},
        {"key": "pronouns", "type": "varchar", "size": 100},
        {"key": "bio", "type": "text"},
        {
            "key": "preferred_contact",
            "type": "varchar",
            "size": 50,
            "default": "email",
        },
        {
            "key": "hours_goal",
            "type": "integer",
            "default": 0,
        },
        {"key": "availability", "type": "text"},
        {"key": "interests", "type": "text"},
        {
            "key": "has_transportation",
            "type": "integer",
            "default": 0,
        },
        {
            "key": "can_work_remote",
            "type": "integer",
            "default": 0,
        },
        {
            "key": "emergency_contact_name",
            "type": "varchar",
            "size": 255,
        },
        {
            "key": "emergency_contact_phone",
            "type": "varchar",
            "size": 50,
        },
        {
            "key": "emergency_contact_relationship",
            "type": "varchar",
            "size": 100,
        },
    ],


    # --------------------------------------------------------
    # ORGANIZATIONS
    # --------------------------------------------------------

    "organizations": [
        {"key": "orgID", "type": "integer", "required": True},
        {"key": "userID", "type": "integer"},
        {
            "key": "org_name",
            "type": "varchar",
            "size": 255,
            "required": True,
        },
        {"key": "description", "type": "text"},
        {"key": "website_link", "type": "url"},
        {"key": "city", "type": "varchar", "size": 255},
        {"key": "country", "type": "varchar", "size": 255},
        {"key": "source_id", "type": "varchar", "size": 255},
        {"key": "ein", "type": "varchar", "size": 100},
        {"key": "org_type", "type": "varchar", "size": 100},
        {"key": "founded_year", "type": "integer"},
        {"key": "contact_person", "type": "varchar", "size": 255},
        {"key": "contact_phone", "type": "varchar", "size": 50},
        {
            "key": "accepting_volunteers",
            "type": "integer",
            "default": 1,
        },
        {"key": "service_area", "type": "text"},
        {
            "key": "remote_friendly",
            "type": "integer",
            "default": 0,
        },
        {"key": "needs_volunteers_for", "type": "text"},
        {"key": "logo_path", "type": "varchar", "size": 500},
        {"key": "created_at", "type": "varchar", "size": 50},
    ],


    # --------------------------------------------------------
    # ORG MEMBERS
    # --------------------------------------------------------

    "org_members": [
        {"key": "memberID", "type": "integer", "required": True},
        {"key": "userID", "type": "integer", "required": True},
        {"key": "orgID", "type": "integer", "required": True},
        {
            "key": "member_role",
            "type": "varchar",
            "size": 100,
            "default": "member",
        },
    ],


    # --------------------------------------------------------
    # OPPORTUNITIES
    # --------------------------------------------------------

    "opportunities": [
        {"key": "opportunityID", "type": "integer", "required": True},
        {"key": "orgID", "type": "integer"},
        {
            "key": "title",
            "type": "varchar",
            "size": 255,
            "required": True,
        },
        {"key": "description", "type": "text"},
        {"key": "category", "type": "varchar", "size": 255},
        {"key": "location", "type": "varchar", "size": 500},
        {"key": "address", "type": "varchar", "size": 500},
        {
            "key": "is_remote",
            "type": "integer",
            "default": 0,
        },
        {"key": "event_date", "type": "varchar", "size": 50},
        {"key": "event_end_date", "type": "varchar", "size": 50},
        {"key": "start_time", "type": "varchar", "size": 50},
        {"key": "end_time", "type": "varchar", "size": 50},
        {"key": "capacity", "type": "integer"},
        {
            "key": "status",
            "type": "varchar",
            "size": 50,
            "default": "open",
        },
        {"key": "required_skills", "type": "text"},
        {"key": "contact_name", "type": "varchar", "size": 255},
        {"key": "contact_email", "type": "email"},
        {"key": "created_at", "type": "varchar", "size": 50},
        {"key": "updated_at", "type": "varchar", "size": 50},
        {"key": "thumbnail", "type": "varchar", "size": 500},
        {"key": "website_link", "type": "url"},
        {"key": "source_id", "type": "varchar", "size": 255},
        {"key": "city", "type": "varchar", "size": 255},
        {
            "key": "state",
            "type": "varchar",
            "size": 50,
            "default": "GA",
        },
        {"key": "high_school", "type": "varchar", "size": 255},
        {"key": "latitude", "type": "float"},
        {"key": "longitude", "type": "float"},
        {
            "key": "timezone",
            "type": "varchar",
            "size": 100,
            "default": "America/New_York",
        },
        {"key": "min_age", "type": "integer"},
        {"key": "max_age", "type": "integer"},
        {"key": "min_grade", "type": "varchar", "size": 100},
        {"key": "max_grade", "type": "varchar", "size": 100},
        {"key": "meeting_point", "type": "varchar", "size": 500},
        {"key": "parking_info", "type": "text"},
        {"key": "accessibility_notes", "type": "text"},
        {"key": "what_to_bring", "type": "text"},
        {"key": "dress_code", "type": "text"},
        {
            "key": "meal_provided",
            "type": "integer",
            "default": 0,
        },
        {
            "key": "background_check_required",
            "type": "integer",
            "default": 0,
        },
        {
            "key": "training_required",
            "type": "integer",
            "default": 0,
        },
        {"key": "training_description", "type": "text"},
    ],


    # --------------------------------------------------------
    # EVENT SIGNUPS
    # --------------------------------------------------------

    "event_signups": [
        {"key": "signupID", "type": "integer", "required": True},
        {"key": "userID", "type": "integer", "required": True},
        {
            "key": "opportunityID",
            "type": "integer",
            "required": True,
        },
        {
            "key": "status",
            "type": "varchar",
            "size": 50,
            "default": "registered",
        },
        {"key": "signup_time", "type": "varchar", "size": 50},
        {"key": "check_in_time", "type": "varchar", "size": 50},
        {"key": "check_out_time", "type": "varchar", "size": 50},
        {
            "key": "hours_logged",
            "type": "float",
            "default": 0,
        },
    ],


    # --------------------------------------------------------
    # NOTIFICATIONS
    # --------------------------------------------------------

    "notifications": [
        {
            "key": "notificationID",
            "type": "integer",
            "required": True,
        },
        {"key": "userID", "type": "integer", "required": True},
        {
            "key": "message",
            "type": "text",
            "required": True,
        },
        {"key": "type", "type": "varchar", "size": 100},
        {
            "key": "related_opportunityID",
            "type": "integer",
        },
        {"key": "created_at", "type": "varchar", "size": 50},
        {"key": "read_at", "type": "varchar", "size": 50},
    ],


    # --------------------------------------------------------
    # OPPORTUNITY INVITATIONS
    # --------------------------------------------------------

    "opportunity_invitations": [
        {
            "key": "invitationID",
            "type": "integer",
            "required": True,
        },
        {"key": "orgID", "type": "integer", "required": True},
        {"key": "userID", "type": "integer", "required": True},
        {
            "key": "opportunityID",
            "type": "integer",
            "required": True,
        },
        {
            "key": "status",
            "type": "varchar",
            "size": 50,
            "required": False,
            "default": "pending",
        },
        {"key": "created_at", "type": "varchar", "size": 50},
        {"key": "responded_at", "type": "varchar", "size": 50},
    ],


    # --------------------------------------------------------
    # BOOKMARKS
    # --------------------------------------------------------

    "bookmarks": [
        {"key": "bookmarkID", "type": "integer", "required": True},
        {"key": "userID", "type": "integer", "required": True},
        {
            "key": "opportunityID",
            "type": "integer",
            "required": True,
        },
        {"key": "created_at", "type": "varchar", "size": 50},
    ],


    # --------------------------------------------------------
    # CAREER CLUSTERS
    # --------------------------------------------------------

    "career_clusters": [
        {"key": "clusterID", "type": "integer", "required": True},
        {
            "key": "name",
            "type": "varchar",
            "size": 255,
            "required": True,
        },
    ],


    # --------------------------------------------------------
    # OPPORTUNITY CLUSTERS
    # --------------------------------------------------------

    "opportunity_clusters": [
        {
            "key": "opportunityID",
            "type": "integer",
            "required": True,
        },
        {
            "key": "clusterID",
            "type": "integer",
            "required": True,
        },
    ],


    # --------------------------------------------------------
    # ORGANIZATION CLUSTERS
    # --------------------------------------------------------

    "organization_clusters": [
        {"key": "orgID", "type": "integer", "required": True},
        {"key": "clusterID", "type": "integer", "required": True},
    ],


    # --------------------------------------------------------
    # VOLUNTEER MATCH
    # --------------------------------------------------------

    "volunteer_match": [
        {"key": "userID", "type": "integer", "required": True},
        {"key": "location", "type": "varchar", "size": 500},
        {"key": "city", "type": "varchar", "size": 255},
        {"key": "high_school", "type": "varchar", "size": 255},
        {"key": "cluster1", "type": "varchar", "size": 255},
        {"key": "cluster2", "type": "varchar", "size": 255},
        {"key": "cluster3", "type": "varchar", "size": 255},
        {"key": "updated_at", "type": "varchar", "size": 50},
    ],


    # --------------------------------------------------------
    # ORGANIZATION VOLUNTEER NOTES
    # --------------------------------------------------------

    "org_volunteer_notes": [
        {"key": "noteID", "type": "integer", "required": True},
        {"key": "orgID", "type": "integer", "required": True},
        {"key": "userID", "type": "integer", "required": True},
        {"key": "note", "type": "text"},
        {"key": "tag", "type": "varchar", "size": 100},
        {"key": "created_at", "type": "varchar", "size": 50},
    ],


    # --------------------------------------------------------
    # ORGANIZATION VOLUNTEER FLAGS
    # --------------------------------------------------------

    "org_volunteer_flags": [
        {"key": "orgID", "type": "integer", "required": True},
        {"key": "userID", "type": "integer", "required": True},
        {
            "key": "banned",
            "type": "integer",
            "default": 0,
        },
        {"key": "created_at", "type": "varchar", "size": 50},
    ],


    # --------------------------------------------------------
    # ANNOUNCEMENTS
    # --------------------------------------------------------

    "announcements": [
        {
            "key": "announcementID",
            "type": "integer",
            "required": True,
        },
        {"key": "orgID", "type": "integer", "required": True},
        {
            "key": "title",
            "type": "varchar",
            "size": 255,
            "required": True,
        },
        {
            "key": "body",
            "type": "text",
            "required": True,
        },
        {
            "key": "pinned",
            "type": "integer",
            "default": 0,
        },
        {"key": "created_at", "type": "varchar", "size": 50},
    ],


    # --------------------------------------------------------
    # USER ORGANIZATION COLORS
    # --------------------------------------------------------

    "user_org_colors": [
        {"key": "userID", "type": "integer", "required": True},
        {"key": "orgID", "type": "integer", "required": True},
        {
            "key": "color",
            "type": "varchar",
            "size": 100,
            "required": True,
        },
    ],


    # --------------------------------------------------------
    # VOLUNTEER ACTIVATION CODES
    # --------------------------------------------------------

    "volunteer_activation_codes": [
        {"key": "userID", "type": "integer", "required": True},
        {
            "key": "code_hash",
            "type": "varchar",
            "size": 500,
            "required": True,
        },
        {
            "key": "expires_at",
            "type": "varchar",
            "size": 50,
            "required": True,
        },
        {
            "key": "attempts",
            "type": "integer",
            "required": True,
            "default": 0,
        },
    ],
}


# ============================================================
# HELPER: CHECK WHETHER A COLUMN ALREADY EXISTS
# ============================================================

def get_existing_columns(table_id):
    """
    Return the keys of columns already present in Appwrite.
    """

    response = tables_db.list_columns(
        database_id=DATABASE_ID,
        table_id=table_id,
    )

    return {
        column.key
        for column in response.columns
    }


# ============================================================
# HELPER: CREATE ONE COLUMN
# ============================================================

def create_column(table_id, column):
    """
    Create one Appwrite column based on our schema definition.
    """

    key = column["key"]
    column_type = column["type"]

    required = column.get("required", False)
    default = column.get("default", None)

    if default is not None:
        required = False

    # Appwrite can still report a conflict if a column was created
    # by a previous run but was not detected by list_columns().
    # The actual create calls are wrapped below so we can safely
    # skip an already-existing column.
    # --------------------------------------------------------
    # VARCHAR
    # --------------------------------------------------------

    try:
        if column_type == "varchar":

            size = column.get("size", 255)

            return tables_db.create_varchar_column(
                database_id=DATABASE_ID,
                table_id=table_id,
                key=key,
                size=size,
                required=required,
                default=default,
            )

        # --------------------------------------------------------
        # TEXT
        # --------------------------------------------------------

        if column_type == "text":

            return tables_db.create_text_column(
                database_id=DATABASE_ID,
                table_id=table_id,
                key=key,
                required=required,
                default=default,
            )

        # --------------------------------------------------------
        # EMAIL
        # --------------------------------------------------------

        if column_type == "email":

            return tables_db.create_email_column(
                database_id=DATABASE_ID,
                table_id=table_id,
                key=key,
                required=required,
                default=default,
            )

        # --------------------------------------------------------
        # URL
        # --------------------------------------------------------

        if column_type == "url":

            return tables_db.create_url_column(
                database_id=DATABASE_ID,
                table_id=table_id,
                key=key,
                required=required,
                default=default,
            )

        # --------------------------------------------------------
        # INTEGER
        # --------------------------------------------------------

        if column_type == "integer":

            return tables_db.create_integer_column(
                database_id=DATABASE_ID,
                table_id=table_id,
                key=key,
                required=required,
                default=default,
            )

        # --------------------------------------------------------
        # FLOAT
        # --------------------------------------------------------

        if column_type == "float":

            return tables_db.create_float_column(
                database_id=DATABASE_ID,
                table_id=table_id,
                key=key,
                required=required,
                default=default,
            )

        raise ValueError(
            f"Unsupported Appwrite column type: {column_type}"
        )
    except Exception as e:
        error_message = str(e)

        if "already exists" in error_message:
            print(f"   ⚠️ Already exists: {key}")
            return None

        raise



# ============================================================
# CREATE ALL COLUMNS
# ============================================================

def create_all_columns():

    print("\n")
    print("=" * 70)
    print("CREATING APPWRITE COLUMNS")
    print("=" * 70)

    total_created = 0
    total_existing = 0

    for table_id, columns in TABLE_COLUMNS.items():

        print(f"\n📋 {table_id}")
        print("-" * 60)

        existing_columns = get_existing_columns(table_id)

        for column in columns:

            key = column["key"]

            # ------------------------------------------------
            # Already exists
            # ------------------------------------------------

            if key in existing_columns:

                print(f"   ℹ️ Already exists: {key}")
                total_existing += 1
                continue

            # ------------------------------------------------
            # Create
            # ------------------------------------------------

            try:

                result = create_column(
                    table_id,
                    column,
                )

                print(
                    f"   ✅ Created: "
                    f"{key} "
                    f"({column['type']})"
                )

                total_created += 1

            except Exception as e:

                print(
                    f"   ❌ Failed: {key}"
                )

                print(f"      {e}")

                raise

    print("\n")
    print("=" * 70)
    print("COLUMN SETUP COMPLETE")
    print("=" * 70)

    print(f"\nColumns created:  {total_created}")
    print(f"Already existed:  {total_existing}")
    print(
        f"Total processed:  "
        f"{total_created + total_existing}"
    )


# ============================================================
# VERIFY DATABASE
# ============================================================

def verify_database():

    print("\nChecking Appwrite database...")

    database = tables_db.get(
        database_id=DATABASE_ID
    )

    print("✅ Database found")
    print(f"   ID:   {database.id}")
    print(f"   Name: {database.name}")


# ============================================================
# VERIFY TABLES
# ============================================================

def verify_tables():

    print("\nChecking Appwrite tables...")

    for table_id in TABLE_COLUMNS:

        table = tables_db.get_table(
            database_id=DATABASE_ID,
            table_id=table_id,
        )

        print(
            f"   ✅ {table.id} "
            f"→ {table.name}"
        )


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 70)
    print("MOXIE SQLITE → APPWRITE SCHEMA MIGRATION")
    print("=" * 70)

    print(f"\nDatabase: {DATABASE_ID}")
    print(f"Project:  {APPWRITE_PROJECT_ID}")

    # --------------------------------------------------------
    # 1. Verify database
    # --------------------------------------------------------

    verify_database()

    # --------------------------------------------------------
    # 2. Verify tables
    # --------------------------------------------------------

    verify_tables()

    # --------------------------------------------------------
    # 3. Create columns
    # --------------------------------------------------------

    create_all_columns()

    # --------------------------------------------------------
    # 4. Finished
    # --------------------------------------------------------

    print("\n")
    print("=" * 70)
    print("🎉 MOXIE APPWRITE SCHEMA READY")
    print("=" * 70)

    print("\nIMPORTANT:")
    print("• Volunteer.db was NOT modified.")
    print("• No SQLite rows were migrated yet.")
    print("• users.password was intentionally NOT copied.")
    print("• Appwrite Auth will manage passwords.")
    print("\nNext step:")
    print("SQLite rows → Appwrite rows")


if __name__ == "__main__":
    main()