import asyncpg


class Database:
    """ชั้นเชื่อมต่อและจัดการฐานข้อมูล Neon (PostgreSQL) แบบ Async"""

    def __init__(self, database_url: str) -> None:
        self.database_url = database_url
        self.pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        self.pool = await asyncpg.create_pool(
            dsn=self.database_url,
            min_size=1,
            max_size=5,
        )
        await self._init_schema()

    async def close(self) -> None:
        if self.pool is not None:
            await self.pool.close()
            self.pool = None

    @property
    def _pool(self) -> asyncpg.Pool:
        if self.pool is None:
            raise RuntimeError("ยังไม่ได้เชื่อมต่อฐานข้อมูล Neon")
        return self.pool

    async def _init_schema(self) -> None:
        async with self._pool.acquire() as conn:
            await conn.execute(
                """
                CREATE TABLE IF NOT EXISTS accounts (
                    id SERIAL PRIMARY KEY,
                    account_name TEXT NOT NULL,
                    chick_id TEXT NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                );

                CREATE UNIQUE INDEX IF NOT EXISTS uq_accounts_name_chick
                    ON accounts (LOWER(account_name), LOWER(chick_id));

                CREATE TABLE IF NOT EXISTS chick_records (
                    id SERIAL PRIMARY KEY,
                    account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
                    record_type TEXT NOT NULL CHECK (record_type IN ('text', 'image')),
                    content TEXT NOT NULL DEFAULT '',
                    image_message_id BIGINT,
                    image_url TEXT NOT NULL DEFAULT '',
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                );

                CREATE INDEX IF NOT EXISTS idx_chick_records_account_id
                    ON chick_records (account_id, created_at DESC);
                """
            )

    async def create_account(self, account_name: str, chick_id: str) -> tuple[bool, asyncpg.Record]:
        """สร้างบัญชี + ไอดีไก่ใหม่ คืนค่า (is_created, row)"""
        clean_name = account_name.strip()
        clean_chick = chick_id.strip()

        existing = await self.get_account(clean_name, clean_chick)
        if existing is not None:
            return False, existing

        row = await self._pool.fetchrow(
            """
            INSERT INTO accounts (account_name, chick_id)
            VALUES ($1, $2)
            RETURNING id, account_name, chick_id, created_at
            """,
            clean_name,
            clean_chick,
        )
        return True, row

    async def get_account(self, account_name: str, chick_id: str) -> asyncpg.Record | None:
        return await self._pool.fetchrow(
            """
            SELECT id, account_name, chick_id, created_at
            FROM accounts
            WHERE LOWER(account_name) = LOWER($1)
              AND LOWER(chick_id) = LOWER($2)
            """,
            account_name.strip(),
            chick_id.strip(),
        )

    async def autocomplete_account_names(self, query: str) -> list[str]:
        rows = await self._pool.fetch(
            """
            SELECT MIN(account_name) AS account_name
            FROM accounts
            WHERE account_name ILIKE $1
            GROUP BY LOWER(account_name)
            ORDER BY MIN(account_name) ASC
            LIMIT 25
            """,
            f"%{query.strip()}%",
        )
        return [r["account_name"] for r in rows]

    async def autocomplete_chick_ids(self, account_name: str, query: str) -> list[str]:
        if account_name.strip():
            rows = await self._pool.fetch(
                """
                SELECT chick_id
                FROM accounts
                WHERE LOWER(account_name) = LOWER($1)
                  AND chick_id ILIKE $2
                ORDER BY chick_id ASC
                LIMIT 25
                """,
                account_name.strip(),
                f"%{query.strip()}%",
            )
        else:
            rows = await self._pool.fetch(
                """
                SELECT MIN(chick_id) AS chick_id
                FROM accounts
                WHERE chick_id ILIKE $1
                GROUP BY LOWER(chick_id)
                ORDER BY MIN(chick_id) ASC
                LIMIT 25
                """,
                f"%{query.strip()}%",
            )
        return [r["chick_id"] for r in rows]

    async def add_text_record(self, account_id: int, content: str) -> asyncpg.Record:
        return await self._pool.fetchrow(
            """
            INSERT INTO chick_records (account_id, record_type, content)
            VALUES ($1, 'text', $2)
            RETURNING id, account_id, record_type, content, created_at
            """,
            account_id,
            content.strip(),
        )

    async def add_image_record(
        self,
        account_id: int,
        image_url: str,
        image_message_id: int | None = None,
        caption: str = "",
    ) -> asyncpg.Record:
        return await self._pool.fetchrow(
            """
            INSERT INTO chick_records (account_id, record_type, content, image_message_id, image_url)
            VALUES ($1, 'image', $2, $3, $4)
            RETURNING id, account_id, record_type, content, image_message_id, image_url, created_at
            """,
            account_id,
            caption.strip(),
            image_message_id,
            image_url,
        )
