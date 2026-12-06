
import os
from dotenv import load_dotenv

from appwrite.client import Client
from appwrite.services.tables_db import TablesDB


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

load_dotenv()

DATABASE_ID = "moxie"

TABLES = [
    "announcements",
    "bookmarks",
    "career_clusters",
    "event_signups",
    "notifications",
    "opportunities",
    "opportunity_clusters",
    "opportunity_invitations",
    "org_members",
    "org_volunteer_flags",
    "org_volunteer_notes",
    "organization_clusters",
    "organizations",
    "user_org_colors",
    "users",
    "volunteer_activation_codes",
    "volunteer_match",
    "volunteer_profiles",
]


# --------------------------------------------------
# APPWRITE CONNECTION
# --------------------------------------------------

client = Client()
client.set_endpoint(os.getenv("APPWRITE_ENDPOINT"))
client.set_project(os.getenv("APPWRITE_PROJECT_ID"))
client.set_key(os.getenv("APPWRITE_API_KEY"))

tables_db = TablesDB(client)


# --------------------------------------------------
# INSPECT EXISTING INDEXES
# --------------------------------------------------

print("=" * 75)
print("                  EXISTING APPWRITE INDEXES")
print("=" * 75)

for table in TABLES:
    print(f"\nTABLE: {table}")
    print("-" * 75)

    try:
        result = tables_db.list_indexes(
            DATABASE_ID,
            table
        )

        indexes = result.indexes

        if not indexes:
            print("   No indexes found.")
            continue

        for index in indexes:
            print(f"   Name: {index.key}")
            print(f"   Type: {index.type}")
            print(f"   Columns: {index.columns}")
            print(f"   Status: {index.status}")

    except Exception as e:
        print(f"   ERROR: {e}")


# --------------------------------------------------
# FINISHED
# --------------------------------------------------

print("\n" + "=" * 75)
print("                    INSPECTION COMPLETE")
print("=" * 75)
