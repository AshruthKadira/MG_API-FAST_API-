import os
import secrets
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException
from psycopg2 import Error, sql
from psycopg2.extras import RealDictCursor
from pydantic import BaseModel, ConfigDict, StringConstraints

from ....db import get_connection
from .structured_records import DIRECTORY_QUALIFIERS, ENTITY_MATCHES, directory_reference


router = APIRouter(tags=["voice tools"])
MAX_PROJECT_MATCHES = 5
DIRECTORY_PREFIXES = {"workforce": "workforce", "client": "clients", "vendor": "vendors"}


class ProjectLookup(BaseModel):
    model_config = ConfigDict(extra="forbid")
    site: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=240)]


def directory_matches(cursor, business, table, term):
    name, aliases, parent_field = ENTITY_MATCHES[table]
    fields = (name, *DIRECTORY_QUALIFIERS[table])
    cursor.execute(sql.SQL("""
        SELECT {}, {} AS reference,
            ARRAY(SELECT a.alias FROM public.{} a WHERE a.business_id=t.business_id
                AND a.{}=t.id AND a.is_verified ORDER BY a.alias) AS verified_aliases
        FROM public.{} t WHERE t.business_id=%s AND t.status='active' AND (
            strpos(lower(btrim(t.{})), %s)>0 OR lower({})=%s OR EXISTS (
                SELECT 1 FROM public.{} a WHERE a.business_id=t.business_id AND a.{}=t.id
                    AND a.is_verified AND strpos(lower(btrim(a.alias)), %s)>0))
        ORDER BY t.{}, t.id LIMIT %s
    """).format(sql.SQL(", ").join(sql.SQL("t.{}").format(sql.Identifier(field)) for field in fields),
                directory_reference(table), sql.Identifier(aliases), sql.Identifier(parent_field),
                sql.Identifier(table), sql.Identifier(name), directory_reference(table),
                sql.Identifier(aliases), sql.Identifier(parent_field), sql.Identifier(name)),
        (business, term, term, term, MAX_PROJECT_MATCHES + 1))
    return [dict(row) for row in cursor.fetchall()]


@router.post("/api/v1/voice/tools/project-lookup")
def project_lookup(body: ProjectLookup, x_voice_lookup_key: str | None = Header(default=None)):
    expected = os.getenv("VOICE_PROJECT_LOOKUP_KEY", "")
    if len(expected) < 32:
        raise HTTPException(503, "Voice project lookup is not configured")
    if not x_voice_lookup_key or not secrets.compare_digest(
        x_voice_lookup_key.encode(), expected.encode()
    ):
        raise HTTPException(401, "Invalid lookup credentials")
    try:
        business_id = str(UUID(os.getenv("VOICE_BUSINESS_ID", "")))
    except ValueError:
        raise HTTPException(503, "Voice business is not configured") from None

    # Use literal substring matching, including verified aliases, scoped to the
    # configured business. A locality can identify several projects.
    site = " ".join(body.site.lower().split())
    prefix, separator, term = site.partition(":")
    table = DIRECTORY_PREFIXES.get(prefix) if separator else None
    if table:
        site = term.strip()
    if len(site) < 2:
        raise HTTPException(422, "Provide a site, project code or client name")
    try:
        with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("SET TRANSACTION READ ONLY")
            cursor.execute("SET LOCAL statement_timeout = '5s'")
            if table:
                rows = directory_matches(cursor, business_id, table, site)
                return {"status": "not_found" if not rows else "matched" if len(rows) == 1 else "ambiguous",
                        "site": body.site, "entity_type": prefix, "matches": rows[:MAX_PROJECT_MATCHES],
                        "more_matches": len(rows) > MAX_PROJECT_MATCHES}
            cursor.execute("""
                WITH search AS (SELECT %s::text AS term)
                SELECT p.project_name, p.project_code, p.area, p.city, p.site_address,
                    p.project_type, p.project_stage, left(p.description, 400) AS project_scope,
                    p.expected_end_date, c.name AS client_name, c.client_type, c.city AS client_city,
                    matches.exact_match
                FROM public.projects p
                JOIN public.clients c ON c.id=p.client_id AND c.business_id=p.business_id
                CROSS JOIN search
                CROSS JOIN LATERAL (
                    SELECT bool_or(lower(btrim(search_value))=search.term) AS exact_match,
                        bool_or(strpos(lower(btrim(search_value)), search.term)>0) AS found
                    FROM (
                        SELECT unnest(ARRAY[p.project_name, p.project_code, p.area, p.city,
                            p.site_address, c.name]) AS search_value
                        UNION ALL
                        SELECT a.alias FROM public.project_aliases a
                        WHERE a.business_id=p.business_id AND a.project_id=p.id AND a.is_verified
                        UNION ALL
                        SELECT a.alias FROM public.client_aliases a
                        WHERE a.business_id=c.business_id AND a.client_id=c.id AND a.is_verified
                    ) search_values
                ) matches
                WHERE p.business_id=%s AND p.status='active' AND matches.found
                ORDER BY matches.exact_match DESC, p.project_name, p.project_code
                LIMIT %s
            """, (site, business_id, MAX_PROJECT_MATCHES + 1))
            rows = [dict(row) for row in cursor.fetchall()]
    except (Error, RuntimeError):
        raise HTTPException(503, "Project lookup unavailable") from None

    status = "not_found" if not rows else "matched" if len(rows) == 1 else "ambiguous"
    return {
        "status": status,
        "site": body.site,
        "matches": rows[:MAX_PROJECT_MATCHES],
        "more_matches": len(rows) > MAX_PROJECT_MATCHES,
    }
