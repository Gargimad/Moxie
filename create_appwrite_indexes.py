
import os
from dotenv import load_dotenv
from appwrite.enums.tables_db_index_type import TablesDBIndexType
from appwrite.client import Client
from appwrite.services.tables_db import TablesDB


# ==================================================
# CONFIGURATION
# ==================================================

load_dotenv()

DATABASE_ID = "moxie"

client = Client()
client.set_endpoint(os.getenv("APPWRITE_ENDPOINT"))
client.set_project(os.getenv("APPWRITE_PROJECT_ID"))
client.set_key(os.getenv("APPWRITE_API_KEY"))

tables_db = TablesDB(client)


# ==================================================
# INDEX DEFINITIONS
# ==================================================
INDEXES = {
    "announcements": [
        ("idx_ann_org", "key", ["orgID"]),
    ],

    "bookmarks": [
        ("idx_bookmark_user", "key", ["userID"]),
        ("idx_bookmark_unique", "unique", ["userID", "opportunityID"]),
    ],

    "career_clusters": [
        ("idx_career_name", "unique", ["name"]),
    ],

    "event_signups": [
        ("idx_signup_opp", "key", ["opportunityID"]),
        ("idx_signup_user", "key", ["userID"]),
        ("idx_signup_unique", "unique", ["userID", "opportunityID"]),
    ],

    "opportunities": [
        ("idx_opp_city", "key", ["city"]),
        ("idx_opp_event_date", "key", ["event_date"]),
        ("idx_opp_org", "key", ["orgID"]),
        ("idx_opp_state", "key", ["state"]),
    ],

    "opportunity_clusters": [
        ("idx_opp_cluster", "key", ["clusterID"]),
        ("idx_opp_cluster_unique", "unique", ["opportunityID", "clusterID"]),
    ],

    "org_members": [
        ("idx_org_members_unique", "unique", ["userID", "orgID"]),
    ],

    "org_volunteer_flags": [
        ("idx_org_flags_unique", "unique", ["orgID", "userID"]),
    ],

    "org_volunteer_notes": [
        ("idx_notes_org_user", "key", ["orgID", "userID"]),
    ],

    "organization_clusters": [
        ("idx_org_clusters_unique", "unique", ["orgID", "clusterID"]),
    ],

    "user_org_colors": [
        ("idx_user_org_colors_unique", "unique", ["userID", "orgID"]),
    ],

    "users": [
        ("idx_users_email", "unique", ["email"]),
    ],

    "volunteer_profiles": [
        ("idx_vol_city", "key", ["city"]),
        ("idx_vol_school", "key", ["high_school"]),
        ("idx_vol_state", "key", ["state"]),
    ],
}


# ==================================================
# CREATE INDEXES
# ==================================================

successful = []
failed = []
skipped = []

print("=" * 75)
print("                 APPWRITE INDEX MIGRATION")
print("=" * 75)

for table_id, indexes in INDEXES.items():

    print(f"\nTABLE: {table_id}")
    print("-" * 75)

    # Get existing indexes
    try:
        existing_result = tables_db.list_indexes(
            DATABASE_ID,
            table_id
        )

        existing_names = {
            index.key for index in existing_result.indexes
        }

    except Exception as e:
        print(f"Could not inspect indexes: {e}")
        failed.append((table_id, "Could not list indexes"))
        continue

    for index_key, index_type, columns in indexes:

        if index_key in existing_names:
            print(f"SKIPPED: {index_key} already exists.")
            skipped.append((table_id, index_key))
            continue

        try:
            tables_db.create_index(
                DATABASE_ID,
                table_id,
                index_key,
                TablesDBIndexType(index_type),
                columns
            )

            print(f"CREATED: {index_key}")
            successful.append((table_id, index_key))

        except Exception as e:
            print(f"FAILED: {index_key}")
            print(f"       {e}")
            failed.append((table_id, index_key))


# ==================================================
# FINAL REPORT
# ==================================================

print("\n" + "=" * 75)
print("                 MIGRATION SUMMARY")
print("=" * 75)

print(f"\nSuccessfully created: {len(successful)}")
print(f"Already existed:      {len(skipped)}")
print(f"Failed:               {len(failed)}")

if successful:
    print("\nSUCCESSFUL INDEXES:")
    for table, index in successful:
        print(f"  {table}: {index}")

if failed:
    print("\nFAILED INDEXES:")
    for table, index in failed:
        print(f"  {table}: {index}")

print("\n" + "=" * 75)
print("                 MIGRATION FINISHED")
print("=" * 75)
