"""
appwritedb.py
==============
Moxie's Appwrite database layer — connection and row-access foundation.

IMPORTANT:
- This file is intended to use an authenticated Appwrite user session.
- NEVER put APPWRITE_API_KEY in this desktop application.
- A user session only has the permissions granted to that user.
- This is the first migration layer, NOT YET a drop-in replacement for db.py.
  The existing db.py contains many business workflows that must be ported and
  tested individually before changing application imports.

Required environment variables:
    APPWRITE_ENDPOINT=https://nyc.cloud.appwrite.io/v1
    APPWRITE_PROJECT_ID=your-project-id
    APPWRITE_DATABASE_ID=moxie

Authentication:
    Obtain a user session through Appwrite Auth, then pass its session secret
    to AppwriteDatabase(session_secret=...). The session secret must be kept
    private and stored only in an appropriate secure credential store.
    Do not place an API key or a long-lived secret in source code.

Install:
    python -m pip install appwrite python-dotenv

The original SQLite db.py and Volunteer.db should remain untouched until the
migration is complete and verified.
"""

from __future__ import annotations

import os
from typing import Any, Iterable, Optional

from dotenv import load_dotenv
from appwrite.client import Client
from appwrite.services.tables_db import TablesDB
from appwrite.query import Query


load_dotenv()

DEFAULT_DATABASE_ID = "moxie"

# These names match the tables created during Moxie's SQLite -> Appwrite
# migration. Do not rename them without updating the Appwrite project too.
TABLES = {
    "users": "users",
    "volunteer_profiles": "volunteer_profiles",
    "organizations": "organizations",
    "org_members": "org_members",
    "opportunities": "opportunities",
    "event_signups": "event_signups",
    "notifications": "notifications",
    "opportunity_invitations": "opportunity_invitations",
    "bookmarks": "bookmarks",
    "career_clusters": "career_clusters",
    "opportunity_clusters": "opportunity_clusters",
    "organization_clusters": "organization_clusters",
    "volunteer_match": "volunteer_match",
    "org_volunteer_notes": "org_volunteer_notes",
    "org_volunteer_flags": "org_volunteer_flags",
    "announcements": "announcements",
    "user_org_colors": "user_org_colors",
    "volunteer_activation_codes": "volunteer_activation_codes",
}


class AppwriteDatabaseError(RuntimeError):
    """Raised when an Appwrite database operation fails."""


class AppwriteConfigurationError(AppwriteDatabaseError):
    """Raised when required Appwrite configuration is missing."""


class AppwriteDatabase:
    """
    Authenticated Appwrite TablesDB access for Moxie.

    The session secret is supplied by the authentication flow. No API key is
    accepted by this class by design.

    Example:
        db = AppwriteDatabase(session_secret=securely_retrieved_session_secret)
        rows = db.list_rows("opportunities")
    """

    def __init__(
        self,
        session_secret: Optional[str] = None,
        endpoint: Optional[str] = None,
        project_id: Optional[str] = None,
        database_id: Optional[str] = None,
        page_size: int = 100,
    ):
        self.endpoint = (
            endpoint or os.getenv("APPWRITE_ENDPOINT", "")
        ).strip()
        self.project_id = (
            project_id or os.getenv("APPWRITE_PROJECT_ID", "")
        ).strip()
        self.database_id = (
            database_id or os.getenv(
                "APPWRITE_DATABASE_ID", DEFAULT_DATABASE_ID
            )
        ).strip()
        self.page_size = max(1, min(int(page_size), 500))

        if not self.endpoint:
            raise AppwriteConfigurationError(
                "APPWRITE_ENDPOINT is missing. Add it to your .env file."
            )
        if not self.project_id:
            raise AppwriteConfigurationError(
                "APPWRITE_PROJECT_ID is missing. Add it to your .env file."
            )
        if not session_secret:
            raise AppwriteConfigurationError(
                "An authenticated Appwrite session is required. "
                "Do not use an admin API key in the desktop app."
            )

        self.client = Client()
        self.client.set_endpoint(self.endpoint)
        self.client.set_project(self.project_id)
        self.client.set_session(session_secret)

        self.tables_db = TablesDB(self.client)
        self._closed = False

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_table(table_id: str) -> str:
        if table_id not in TABLES:
            raise ValueError(
                f"Unknown Moxie table '{table_id}'. "
                f"Expected one of: {', '.join(TABLES)}"
            )
        return TABLES[table_id]

    @staticmethod
    def _row_data(row: Any) -> dict:
        """
        Normalize an Appwrite Row SDK model into a plain dictionary.

        The Python SDK returns typed model objects. Depending on SDK version,
        row.data may be a dict or the model may expose model_dump()/to_dict().
        """
        if row is None:
            return {}

        data = getattr(row, "data", None)
        if isinstance(data, dict):
            result = dict(data)
        elif hasattr(row, "model_dump"):
            dumped = row.model_dump()
            result = dict(dumped.get("data") or {})
            for key in ("$id", "$createdAt", "$updatedAt", "$permissions"):
                if key in dumped:
                    result[key] = dumped[key]
        elif hasattr(row, "to_dict"):
            dumped = row.to_dict()
            result = dict(dumped.get("data") or {})
            for key in ("$id", "$createdAt", "$updatedAt", "$permissions"):
                if key in dumped:
                    result[key] = dumped[key]
        else:
            result = {}

        # Preserve Appwrite metadata where the SDK exposes it as attributes.
        for attr, key in (
            ("id", "$id"),
            ("created_at", "$createdAt"),
            ("updated_at", "$updatedAt"),
            ("permissions", "$permissions"),
        ):
            value = getattr(row, attr, None)
            if value is not None and key not in result:
                result[key] = value

        return result

    @staticmethod
    def _as_list(value: Any) -> list:
        if value is None:
            return []
        if isinstance(value, list):
            return value
        if isinstance(value, tuple):
            return list(value)
        return [value]

    def _ensure_open(self) -> None:
        if self._closed:
            raise AppwriteDatabaseError(
                "This AppwriteDatabase instance has been closed."
            )

    def _call(self, operation: str, callback):
        self._ensure_open()
        try:
            return callback()
        except Exception as exc:
            raise AppwriteDatabaseError(
                f"Appwrite operation '{operation}' failed: {exc}"
            ) from exc

    # ------------------------------------------------------------------
    # Generic row operations
    # ------------------------------------------------------------------

    def list_rows(
        self,
        table_id: str,
        queries: Optional[Iterable[str]] = None,
        limit: Optional[int] = None,
    ) -> list[dict]:
        """
        Return rows from a table, automatically paginating.

        `queries` accepts Appwrite Query strings, for example:
            [Query.equal("userID", [123])]
        """
        table_id = self._validate_table(table_id)
        query_list = list(queries or [])
        requested_limit = None if limit is None else max(0, int(limit))

        if requested_limit == 0:
            return []

        def fetch():
            output: list[dict] = []
            offset = 0

            while True:
                remaining = (
                    self.page_size
                    if requested_limit is None
                    else min(self.page_size, requested_limit - len(output))
                )
                if remaining <= 0:
                    break

                page_queries = list(query_list)
                page_queries.append(Query.limit(remaining))
                page_queries.append(Query.offset(offset))

                response = self.tables_db.list_rows(
                    database_id=self.database_id,
                    table_id=table_id,
                    queries=page_queries,
                )

                page = getattr(response, "rows", None)
                if page is None and isinstance(response, dict):
                    page = response.get("rows", [])
                page = list(page or [])

                output.extend(self._row_data(row) for row in page)

                if len(page) < remaining:
                    break
                offset += len(page)

            return output

        return self._call(f"list_rows:{table_id}", fetch)

    def get_row(self, table_id: str, row_id: str) -> Optional[dict]:
        table_id = self._validate_table(table_id)

        def fetch():
            row = self.tables_db.get_row(
                database_id=self.database_id,
                table_id=table_id,
                row_id=str(row_id),
            )
            return self._row_data(row)

        return self._call(f"get_row:{table_id}", fetch)

    def create_row(
        self,
        table_id: str,
        data: dict,
        row_id: str = "unique()",
        permissions: Optional[list[str]] = None,
    ) -> dict:
        table_id = self._validate_table(table_id)
        if not isinstance(data, dict) or not data:
            raise ValueError("Row data must be a non-empty dictionary.")

        def create():
            kwargs = {
                "database_id": self.database_id,
                "table_id": table_id,
                "row_id": row_id,
                "data": data,
            }
            if permissions is not None:
                kwargs["permissions"] = permissions
            row = self.tables_db.create_row(**kwargs)
            return self._row_data(row)

        return self._call(f"create_row:{table_id}", create)

    def update_row(
        self,
        table_id: str,
        row_id: str,
        data: dict,
        permissions: Optional[list[str]] = None,
    ) -> dict:
        table_id = self._validate_table(table_id)
        if not isinstance(data, dict) or not data:
            raise ValueError("Update data must be a non-empty dictionary.")

        def update():
            kwargs = {
                "database_id": self.database_id,
                "table_id": table_id,
                "row_id": str(row_id),
                "data": data,
            }
            if permissions is not None:
                kwargs["permissions"] = permissions
            row = self.tables_db.update_row(**kwargs)
            return self._row_data(row)

        return self._call(f"update_row:{table_id}", update)

    def delete_row(self, table_id: str, row_id: str) -> bool:
        table_id = self._validate_table(table_id)

        def delete():
            self.tables_db.delete_row(
                database_id=self.database_id,
                table_id=table_id,
                row_id=str(row_id),
            )
            return True

        return bool(self._call(f"delete_row:{table_id}", delete))

    def find_one(
        self,
        table_id: str,
        column: str,
        value: Any,
    ) -> Optional[dict]:
        rows = self.list_rows(
            table_id,
            queries=[Query.equal(column, [value])],
            limit=1,
        )
        return rows[0] if rows else None

    def find_many(
        self,
        table_id: str,
        column: str,
        value: Any,
        limit: Optional[int] = None,
    ) -> list[dict]:
        return self.list_rows(
            table_id,
            queries=[Query.equal(column, [value])],
            limit=limit,
        )

    def count_rows(
        self,
        table_id: str,
        queries: Optional[Iterable[str]] = None,
    ) -> int:
        # Counting through paginated rows avoids relying on response shape
        # differences between Appwrite SDK releases.
        return len(self.list_rows(table_id, queries=queries))

    # ------------------------------------------------------------------
    # Moxie-specific read helpers (initial port)
    # ------------------------------------------------------------------

    def email_exists(self, email: str) -> bool:
        normalized = (email or "").strip().lower()
        if not normalized:
            return False
        return self.find_one("users", "email", normalized) is not None

    def get_user_by_email(self, email: str) -> Optional[dict]:
        normalized = (email or "").strip().lower()
        if not normalized:
            return None
        user = self.find_one("users", "email", normalized)
        if not user:
            return None
        # Never return any legacy password-like field to the UI.
        user.pop("password", None)
        return user

    def get_user_profile(self, user_id: int) -> Optional[dict]:
        user = self.find_one("users", "userID", int(user_id))
        if not user:
            return None

        user.pop("password", None)
        role = user.get("role")

        if role == "volunteer":
            profile = self.find_one(
                "volunteer_profiles", "userID", int(user_id)
            )
            if profile:
                user.update(profile)
        elif role == "org":
            organization = self.find_one(
                "organizations", "userID", int(user_id)
            )
            if organization:
                user.update(organization)

        return user

    def get_all_opportunities(self, limit: int = 500) -> list[dict]:
        return self.list_rows("opportunities", limit=limit)

    def get_opportunity_by_id(
        self, opportunity_id: int
    ) -> Optional[dict]:
        return self.find_one(
            "opportunities", "opportunityID", int(opportunity_id)
        )

    def get_opportunities_by_org(self, org_id: int) -> list[dict]:
        return self.find_many("opportunities", "orgID", int(org_id))

    def get_notifications(
        self, user_id: int, limit: int = 50
    ) -> list[dict]:
        return self.list_rows(
            "notifications",
            queries=[Query.equal("userID", [int(user_id)])],
            limit=limit,
        )

    def get_bookmarked_ids(self, user_id: int) -> list[int]:
        rows = self.find_many("bookmarks", "userID", int(user_id))
        return [
            int(row["opportunityID"])
            for row in rows
            if row.get("opportunityID") is not None
        ]

    # ------------------------------------------------------------------
    # Explicitly unavailable legacy workflows
    # ------------------------------------------------------------------

    @staticmethod
    def _not_yet_ported(method_name: str):
        raise NotImplementedError(
            f"{method_name} has not yet been ported from db.py. "
            "Do not switch the UI to AppwriteDatabase until this workflow "
            "has been implemented and tested."
        )

    def register_user(self, email, password, role, **profile):
        return self._not_yet_ported("register_user")

    def authenticate(self, email, password):
        return self._not_yet_ported("authenticate")

    def import_volunteer_roster(self, org_id, volunteers):
        return self._not_yet_ported("import_volunteer_roster")

    def get_migrated_volunteers(self, org_id):
        return self._not_yet_ported("get_migrated_volunteers")

    def set_volunteer_activation_code(self, org_id, user_id, code):
        return self._not_yet_ported("set_volunteer_activation_code")

    def activate_imported_volunteer(self, email, code, password):
        return self._not_yet_ported("activate_imported_volunteer")

    def update_organization_profile(self, user_id, org_id, fields):
        return self._not_yet_ported("update_organization_profile")

    def update_imported_volunteer_profile(self, org_id, user_id, fields):
        return self._not_yet_ported("update_imported_volunteer_profile")

    def update_user_profile(self, user_id, fields):
        return self._not_yet_ported("update_user_profile")

    def change_password(self, user_id, old, new):
        return self._not_yet_ported("change_password")

    def set_mfa_enabled(self, user_id, enabled):
        return self._not_yet_ported("set_mfa_enabled")

    def update_volunteer_profile(self, user_id, **fields):
        return self._not_yet_ported("update_volunteer_profile")

    def search_volunteers_by_city(self, city, state="GA"):
        return self._not_yet_ported("search_volunteers_by_city")

    def search_volunteers_by_high_school(self, high_school):
        return self._not_yet_ported("search_volunteers_by_high_school")

    def get_or_create_organization(self, *args, **kwargs):
        return self._not_yet_ported("get_or_create_organization")

    def get_or_create_external_org(self, org_name):
        return self._not_yet_ported("get_or_create_external_org")

    def get_organizations(self, user_id):
        return self._not_yet_ported("get_organizations")

    def search_organizations(self, *args, **kwargs):
        return self._not_yet_ported("search_organizations")

    def join_organization(self, user_id, org_id):
        return self._not_yet_ported("join_organization")

    def leave_organization(self, user_id, org_id):
        return self._not_yet_ported("leave_organization")

    def get_user_org_colors(self, user_id):
        return self._not_yet_ported("get_user_org_colors")

    def set_user_org_color(self, user_id, org_id, color):
        return self._not_yet_ported("set_user_org_color")

    def clear_user_org_color(self, user_id, org_id):
        return self._not_yet_ported("clear_user_org_color")

    def get_all_opportunities_with_links(self, limit=500):
        return self._not_yet_ported("get_all_opportunities_with_links")

    def get_soonest_opportunities(self, limit=10):
        return self._not_yet_ported("get_soonest_opportunities")

    def get_newest_opportunities(self, limit=10):
        return self._not_yet_ported("get_newest_opportunities")

    def get_remote_opportunities(self, limit=10):
        return self._not_yet_ported("get_remote_opportunities")

    def get_distinct_categories(self):
        return self._not_yet_ported("get_distinct_categories")

    def search_opportunities_filtered(self, *args, **kwargs):
        return self._not_yet_ported("search_opportunities_filtered")

    def search_opportunities(self, keyword, category="All", limit=25):
        return self._not_yet_ported("search_opportunities")

    def add_opportunity(self, *args, **kwargs):
        return self._not_yet_ported("add_opportunity")

    def update_opportunity(self, opportunity_id, **fields):
        return self._not_yet_ported("update_opportunity")

    def get_recent_signups_for_org(self, org_id, limit=10):
        return self._not_yet_ported("get_recent_signups_for_org")

    def get_org_stats(self, org_id):
        return self._not_yet_ported("get_org_stats")

    def get_upcoming_for_org(self, org_id, limit=3):
        return self._not_yet_ported("get_upcoming_for_org")

    def register_for_opportunity(self, user_id, opportunity_id):
        return self._not_yet_ported("register_for_opportunity")

    def cancel_signup(self, user_id, opportunity_id):
        return self._not_yet_ported("cancel_signup")

    def check_in(self, user_id, opportunity_id):
        return self._not_yet_ported("check_in")

    def check_out(self, user_id, opportunity_id):
        return self._not_yet_ported("check_out")

    def get_signups_for_volunteer(self, user_id):
        return self._not_yet_ported("get_signups_for_volunteer")

    def get_signup(self, user_id, opportunity_id):
        return self._not_yet_ported("get_signup")

    def get_signups_for_opportunity(self, opportunity_id):
        return self._not_yet_ported("get_signups_for_opportunity")

    def get_signups_for_opportunity_detailed(self, opportunity_id):
        return self._not_yet_ported("get_signups_for_opportunity_detailed")

    def get_org_volunteers(self, org_id):
        return self._not_yet_ported("get_org_volunteers")

    def get_volunteer_history_for_org(self, org_id, user_id):
        return self._not_yet_ported("get_volunteer_history_for_org")

    def get_volunteer_profile_for_org(self, org_id, user_id):
        return self._not_yet_ported("get_volunteer_profile_for_org")

    def get_volunteer_notes(self, org_id, user_id):
        return self._not_yet_ported("get_volunteer_notes")

    def add_volunteer_note(self, org_id, user_id, note, tag=None):
        return self._not_yet_ported("add_volunteer_note")

    def delete_volunteer_note(self, note_id):
        return self._not_yet_ported("delete_volunteer_note")

    def set_volunteer_banned(self, org_id, user_id, banned):
        return self._not_yet_ported("set_volunteer_banned")

    def verify_signup_hours(self, signup_id, verified_by, hours=None):
        return self._not_yet_ported("verify_signup_hours")

    def unverify_signup(self, signup_id):
        return self._not_yet_ported("unverify_signup")

    def set_signup_no_show(self, signup_id, no_show):
        return self._not_yet_ported("set_signup_no_show")

    def set_signup_org_notes(self, signup_id, notes):
        return self._not_yet_ported("set_signup_org_notes")

    def add_manual_signup(self, org_id, opportunity_id, user_id):
        return self._not_yet_ported("add_manual_signup")

    def get_org_hours_report(self, *args, **kwargs):
        return self._not_yet_ported("get_org_hours_report")

    def get_org_volunteer_leaderboard(self, org_id, limit=10):
        return self._not_yet_ported("get_org_volunteer_leaderboard")

    def add_notification(self, user_id, message, type_=None, **kwargs):
        return self._not_yet_ported("add_notification")

    def notify_upcoming_signup(self, *args, **kwargs):
        return self._not_yet_ported("notify_upcoming_signup")

    def create_opportunity_invitation(self, org_id, user_id, opportunity_id):
        return self._not_yet_ported("create_opportunity_invitation")

    def respond_to_opportunity_invitation(
        self, user_id, invitation_id, response
    ):
        return self._not_yet_ported("respond_to_opportunity_invitation")

    def mark_notification_read(self, user_id, notification_id):
        return self._not_yet_ported("mark_notification_read")

    def mark_notifications_read(self, user_id):
        return self._not_yet_ported("mark_notifications_read")

    def add_announcement(self, org_id, title, body, pinned=0):
        return self._not_yet_ported("add_announcement")

    def get_announcements_for_org(self, org_id, limit=50):
        return self._not_yet_ported("get_announcements_for_org")

    def delete_announcement(self, announcement_id):
        return self._not_yet_ported("delete_announcement")

    def set_announcement_pinned(self, announcement_id, pinned):
        return self._not_yet_ported("set_announcement_pinned")

    def get_announcements_for_volunteer(self, user_id, limit=50):
        return self._not_yet_ported("get_announcements_for_volunteer")

    def toggle_bookmark(self, user_id, opportunity_id):
        return self._not_yet_ported("toggle_bookmark")

    def is_bookmarked(self, user_id, opportunity_id):
        return self._not_yet_ported("is_bookmarked")

    def get_bookmarked_opportunities(self, user_id):
        return self._not_yet_ported("get_bookmarked_opportunities")

    def get_career_clusters(self):
        return self._not_yet_ported("get_career_clusters")

    def set_opportunity_clusters(self, opportunity_id, cluster_names):
        return self._not_yet_ported("set_opportunity_clusters")

    def get_opportunity_clusters(self, opportunity_id):
        return self._not_yet_ported("get_opportunity_clusters")

    def set_organization_clusters(self, org_id, cluster_names):
        return self._not_yet_ported("set_organization_clusters")

    def get_organization_clusters(self, org_id):
        return self._not_yet_ported("get_organization_clusters")

    def save_volunteer_match(self, *args, **kwargs):
        return self._not_yet_ported("save_volunteer_match")

    def get_volunteer_match(self, user_id):
        return self._not_yet_ported("get_volunteer_match")

    def backup_to(self, path):
        return self._not_yet_ported("backup_to")

    def restore_from(self, path):
        return self._not_yet_ported("restore_from")

    def get_recommended_volunteers_for_opportunity(self, *args, **kwargs):
        return self._not_yet_ported("get_recommended_volunteers_for_opportunity")

    def get_available_volunteers_for_opportunity(self, org_id, opportunity_id):
        return self._not_yet_ported("get_available_volunteers_for_opportunity")

    def notify_volunteers_about_opportunity(self, opportunity_id):
        return self._not_yet_ported("notify_volunteers_about_opportunity")

    def close(self) -> None:
        """
        Mark this wrapper closed. The Appwrite SDK does not require a
        database connection close operation.
        """
        self._closed = True


# Alias for code that prefers the shorter name.
AppwriteDB = AppwriteDatabase
