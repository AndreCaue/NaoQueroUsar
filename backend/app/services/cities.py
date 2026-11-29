"""City / sort whitelists shared by the public and admin routes (D-05/D-06b).

The URL and the API speak slugs (``americana``), the DB stores the accented
canonical form (``Americana``) and the UI renders the label. Both routers must
resolve the three spellings identically, so the table lives here instead of in
one router importing another router's private helper.
"""

from typing import Final

# Explicit, safe alias table only (D-09/D-10/D-11). No SBO, no Remoto, no legacy capitals.
CITY_ALIASES: Final[dict[str, str]] = {
    "americana": "Americana",
    "nova odessa": "Nova Odessa",
    "nova-odessa": "Nova Odessa",
    "sumare": "Sumaré",
    "sumaré": "Sumaré",
    "santa barbara d oeste": "Santa Bárbara d'Oeste",
    "santa barbara d'oeste": "Santa Bárbara d'Oeste",
    "santa barbara d\u2019oeste": "Santa Bárbara d'Oeste",
    "santa bárbara d oeste": "Santa Bárbara d'Oeste",
    "santa bárbara d'oeste": "Santa Bárbara d'Oeste",
    "santa bárbara d\u2019oeste": "Santa Bárbara d'Oeste",
    "santa barbara doeste": "Santa Bárbara d'Oeste",
    "santa bárbara doeste": "Santa Bárbara d'Oeste",
    "santa-barbara-doeste": "Santa Bárbara d'Oeste",
}

CANONICAL_TO_SLUG: Final[dict[str, str]] = {
    "Americana": "americana",
    "Nova Odessa": "nova-odessa",
    "Santa Bárbara d'Oeste": "santa-barbara-doeste",
    "Sumaré": "sumare",
}

# Fixed pt-BR alphabetical display order (D-15).
ACTIVE_CITY_SLUG_ORDER: Final[tuple[str, ...]] = (
    "americana",
    "nova-odessa",
    "santa-barbara-doeste",
    "sumare",
)


def canonical_to_slug(value: str | None) -> str | None:
    """Map a canonical DB city name to the supported public slug."""
    if not value:
        return None
    return CANONICAL_TO_SLUG.get(value.strip())


def resolve_city(value: str | None) -> str | None:
    """Whitelist the city (slug/canonical/label); anything else is ``None``."""
    if not value:
        return None
    return CITY_ALIASES.get(value.strip().lower())


def resolve_sort(value: str) -> str:
    """Only ``antigas`` changes the order; everything else is ``recentes``."""
    return "antigas" if value.strip().lower() == "antigas" else "recentes"
