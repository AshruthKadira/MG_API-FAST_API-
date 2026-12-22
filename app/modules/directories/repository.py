from uuid import UUID

from fastapi import HTTPException
from psycopg2 import sql


class DirectoryRepository:
    def __init__(self, table: str, columns: tuple[str, ...], search_column: str):
        self.table = sql.Identifier("public", table)
        self.table_name = table
        if table == "events":
            columns = tuple(column for column in columns if column != "participants")
        self.columns = sql.SQL(", ").join(map(sql.Identifier, columns))
        self.select_columns = self.columns
        if table == "events":
            self.select_columns += sql.SQL(""", COALESCE((
                SELECT jsonb_agg(jsonb_build_object('workforce_id', w.id, 'full_name', w.full_name,
                    'participation_role', ep.participation_role) ORDER BY w.full_name,w.id)
                FROM public.event_participants ep JOIN public.workforce w
                    ON w.id=ep.workforce_id AND w.business_id=ep.business_id
                WHERE ep.business_id=t.business_id AND ep.event_id=t.id
            ), '[]'::jsonb) AS participants""")
        self.search_column = sql.Identifier(search_column)
        self.filterable = frozenset(columns) & {"status", "client_id", "vendor_id", "project_id", "workforce_id", "event_id"}

    def list(
        self, cursor, business_id: UUID, search: str, field_filters: dict[str, str | UUID | None],
        limit: int, offset: int,
    ):
        search_fields = [self.search_column]
        if self.table_name == "projects":
            search_fields.extend(map(sql.Identifier, ("project_code", "area", "city")))
        clauses = [sql.SQL("strpos(lower({}), lower(%s)) > 0").format(field) for field in search_fields]
        parameters: list[str | int] = [str(business_id), *([search] * len(search_fields))]
        aliases = {"projects": ("project_aliases", "project_id"), "workforce": ("workforce_aliases", "workforce_id"),
                   "vendors": ("vendor_aliases", "vendor_id"), "clients": ("client_aliases", "client_id")}
        if self.table_name in aliases and search:
            table, parent = aliases[self.table_name]
            clauses.append(sql.SQL("""EXISTS (SELECT 1 FROM {} a WHERE a.business_id = t.business_id
                AND a.{} = t.id AND a.is_verified AND strpos(lower(a.alias), lower(%s)) > 0)""")
                .format(sql.Identifier("public", table), sql.Identifier(parent)))
            parameters.append(search)
        filters = [sql.SQL("business_id = %s"), sql.SQL("({})").format(sql.SQL(" OR ").join(clauses))]
        for field, value in field_filters.items():
            if value is None:
                continue
            if field not in self.filterable:
                raise HTTPException(422, f"{field} filtering is unavailable for this resource")
            filters.append(sql.SQL("{} = %s").format(sql.Identifier(field)))
            parameters.append(str(value))
        cursor.execute(sql.SQL("""
            SELECT {columns} FROM {table} t
            WHERE {filters}
            ORDER BY lower({search_column}), id
            LIMIT %s OFFSET %s
        """).format(columns=self.select_columns, table=self.table, search_column=self.search_column,
                   filters=sql.SQL(" AND ").join(filters)), (*parameters, limit, offset))
        return cursor.fetchall()

    def get(self, cursor, business_id: UUID, record_id: UUID):
        cursor.execute(sql.SQL("SELECT {} FROM {} t WHERE business_id = %s AND id = %s")
                       .format(self.select_columns, self.table), (str(business_id), str(record_id)))
        return self.require_row(cursor)

    def create(self, cursor, business_id: UUID, data: dict):
        values = {"business_id": str(business_id), **data}
        cursor.execute(sql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING {}").format(
            self.table, sql.SQL(", ").join(map(sql.Identifier, values)),
            sql.SQL(", ").join(sql.Placeholder() for _ in values), self.columns,
        ), tuple(values.values()))
        row = self.require_row(cursor)
        return self.get(cursor, business_id, row["id"]) if self.table_name == "events" else row

    def replace(self, cursor, business_id: UUID, record_id: UUID, data: dict):
        fields = sql.SQL(", ").join(sql.SQL("{} = %s").format(sql.Identifier(key)) for key in data)
        cursor.execute(sql.SQL("""
            UPDATE {} SET {}, updated_at = now()
            WHERE business_id = %s AND id = %s RETURNING {}
        """).format(self.table, fields, self.columns), (*data.values(), str(business_id), str(record_id)))
        row = self.require_row(cursor)
        return self.get(cursor, business_id, row["id"]) if self.table_name == "events" else row

    def delete(self, cursor, business_id: UUID, record_id: UUID):
        cursor.execute(sql.SQL("DELETE FROM {} WHERE business_id = %s AND id = %s RETURNING id")
                       .format(self.table), (str(business_id), str(record_id)))
        self.require_row(cursor)

    @staticmethod
    def require_row(cursor):
        row = cursor.fetchone()
        if row is None:
            raise HTTPException(404, "Record not found")
        return row
