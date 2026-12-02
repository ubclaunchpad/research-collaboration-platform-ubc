"""Student profiles, one per logged-in user.

ponytail: kept in memory, so profiles are lost when the server restarts.
Swap for a Supabase table (one row per auth user, row-level security so a
student only sees their own row) once the schema migration has it.
"""

_profiles: dict[str, dict] = {}


def get_profile(user_id: str) -> dict | None:
    return _profiles.get(user_id)


def save_profile(user_id: str, profile: dict) -> None:
    _profiles[user_id] = profile
