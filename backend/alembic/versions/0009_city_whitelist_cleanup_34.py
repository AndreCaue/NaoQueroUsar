"""deterministic cleanup of jobs outside v1.6 4-city whitelist

Revision ID: 0009_city_whitelist_cleanup_34
Revises: 0008_instagram_publish_reconciliation
Create Date: 2026-11-29

Phase 34 (CITY-02, D-01..D-04, D-08): remove jobs whose city is outside the
canonical regional whitelist. Cascades accepted and documented: deleting jobs
cascades to social_posts and social_media_assets; social_post_logs cascade from
social_posts. Evidence is logged as [CITY-34 CLEANUP PRE/POST] and mirrored to
.planning/phases/34-city-contract-cleanup-and-compatibility/34-CLEANUP-EVIDENCE.md.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy import bindparam

# revision identifiers, used by Alembic.
revision: str = "0009_city_whitelist_cleanup_34"
down_revision: str | None = "0008_instagram_publish_reconciliation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

WHITELIST = ("Americana", "Nova Odessa", "Santa Bárbara d'Oeste", "Sumaré")

# NULL is also outside the canonical whitelist.
OUTSIDE_WHITELIST = "(city IS NULL OR city NOT IN :whitelist)"


def _execute_whitelist_query(bind, stmt: str):
    """Execute a statement using SQLAlchemy's expanding whitelist parameter."""
    statement = sa.text(stmt).bindparams(
        bindparam("whitelist", expanding=True)
    )
    return bind.execute(statement, {"whitelist": WHITELIST})


def _scalar_int(bind, stmt: str, params: dict | None = None) -> int:
    params = params or {}

    if "whitelist" in params:
        value = _execute_whitelist_query(bind, stmt).scalar_one()
    else:
        value = bind.execute(sa.text(stmt), params).scalar_one()

    return int(value or 0)


def upgrade() -> None:
    bind = op.get_bind()

    pre_rows = (
        _execute_whitelist_query(
            bind,
            f"""
            SELECT city, status::text AS status, COUNT(*)::int AS n
            FROM jobs
            WHERE {OUTSIDE_WHITELIST}
            GROUP BY city, status
            ORDER BY city, status
            """,
        )
        .mappings()
        .all()
    )

    pre_by_city_status = [
        {
            "city": row["city"],
            "status": row["status"],
            "count": int(row["n"]),
        }
        for row in pre_rows
    ]

    total_outside = _scalar_int(
        bind,
        f"""
        SELECT COUNT(*)::int
        FROM jobs
        WHERE {OUTSIDE_WHITELIST}
        """,
        {"whitelist": WHITELIST},
    )

    remoto_count = _scalar_int(
        bind,
        "SELECT COUNT(*)::int FROM jobs WHERE city = :city",
        {"city": "Remoto"},
    )

    social_posts_impacted = _scalar_int(
        bind,
        f"""
        SELECT COUNT(*)::int
        FROM social_posts
        WHERE job_id IN (
            SELECT id
            FROM jobs
            WHERE {OUTSIDE_WHITELIST}
        )
        """,
        {"whitelist": WHITELIST},
    )

    social_media_assets_impacted = _scalar_int(
        bind,
        f"""
        SELECT COUNT(*)::int
        FROM social_media_assets
        WHERE job_id IN (
            SELECT id
            FROM jobs
            WHERE {OUTSIDE_WHITELIST}
        )
        """,
        {"whitelist": WHITELIST},
    )

    print(
        "[CITY-34 CLEANUP PRE] deterministic inventory "
        "(D-01/D-02/D-03/D-04/D-08)"
    )
    print(f"[CITY-34 CLEANUP PRE] whitelist={list(WHITELIST)}")
    print(
        f"[CITY-34 CLEANUP PRE] total_outside_whitelist={total_outside}"
    )
    print(f"[CITY-34 CLEANUP PRE] remoto_count={remoto_count}")
    print(f"[CITY-34 CLEANUP PRE] by_city_status={pre_by_city_status}")
    print(
        f"[CITY-34 CLEANUP PRE] social_posts_impacted={social_posts_impacted}"
    )
    print(
        "[CITY-34 CLEANUP PRE] "
        f"social_media_assets_impacted={social_media_assets_impacted}"
    )
    print(
        "[CITY-34 CLEANUP PRE] "
        "social_post_logs_cascade=via social_posts ON DELETE CASCADE "
        "(count tracked through social_posts_impacted)"
    )

    # Delete every job outside the canonical whitelist.
    # bind.execute receives the actual SQL parameters.
    # D-01/D-04.
    _execute_whitelist_query(
        bind,
        f"""
        DELETE FROM jobs
        WHERE {OUTSIDE_WHITELIST}
        """,
    )

    remaining_outside = _scalar_int(
        bind,
        f"""
        SELECT COUNT(*)::int
        FROM jobs
        WHERE {OUTSIDE_WHITELIST}
        """,
        {"whitelist": WHITELIST},
    )

    remaining_distinct_outside = [
        row["city"]
        for row in (
            _execute_whitelist_query(
                bind,
                f"""
                SELECT DISTINCT city
                FROM jobs
                WHERE {OUTSIDE_WHITELIST}
                ORDER BY city
                """,
            )
            .mappings()
            .all()
        )
    ]

    print("[CITY-34 CLEANUP POST] deterministic summary")
    print(
        "[CITY-34 CLEANUP POST] "
        f"remaining_outside_whitelist={remaining_outside}"
    )
    print(
        "[CITY-34 CLEANUP POST] "
        f"remaining_distinct_outside_whitelist={remaining_distinct_outside}"
    )
    print(
        "[CITY-34 CLEANUP POST] deletion_complete="
        + ("true" if remaining_outside == 0 else "false")
    )


def downgrade() -> None:
    # Irreversible data cleanup: deleted jobs cannot be restored by downgrade.
    # Restore requires a database backup taken before running this migration.
    pass
