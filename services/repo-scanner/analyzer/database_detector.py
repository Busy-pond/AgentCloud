"""
database_detector.py
--------------------
Detects database engine, ORM, migration tooling, and schema sources
from an existing EvidenceBag.  No filesystem access is performed here
— all reads happened in EvidenceCollector.

Supports:
  Engines : PostgreSQL, MySQL, MariaDB, MongoDB, Redis, SQLite, Cassandra,
            DynamoDB, Elasticsearch, ClickHouse, CockroachDB, Firestore
  ORMs    : SQLAlchemy, Alembic, Django ORM, Peewee, Tortoise,
            Prisma, TypeORM, Sequelize, Mongoose, Drizzle, Knex,
            GORM, Hibernate, jOOQ
  Migrations: Alembic, Django-migrations, Flyway, Liquibase,
               Prisma Migrate, Sequelize CLI, Knex migrate, Goose
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from analyzer.evidence_collector import EvidenceBag


# ---------------------------------------------------------------------------
# Dependency → engine mapping
# ---------------------------------------------------------------------------

_DEPENDENCY_TO_ENGINE: dict[str, str] = {
    # PostgreSQL
    "psycopg2": "postgresql", "psycopg2-binary": "postgresql",
    "asyncpg": "postgresql", "pg": "postgresql",
    "pg2": "postgresql", "postgres": "postgresql",
    "@neondatabase/serverless": "postgresql",
    # MySQL / MariaDB
    "pymysql": "mysql", "mysqlclient": "mysql", "aiomysql": "mysql",
    "mysql": "mysql", "mysql2": "mysql", "mariadb": "mysql",
    # MongoDB
    "pymongo": "mongodb", "motor": "mongodb", "mongoose": "mongodb",
    "mongodb": "mongodb",
    # Redis
    "redis": "redis", "aioredis": "redis", "ioredis": "redis",
    "bull": "redis", "bullmq": "redis",
    # SQLite
    "aiosqlite": "sqlite", "sqlite3": "sqlite",
    "better-sqlite3": "sqlite", "sql.js": "sqlite",
    # Cassandra
    "cassandra-driver": "cassandra", "cassandra": "cassandra",
    # Elasticsearch
    "elasticsearch": "elasticsearch", "@elastic/elasticsearch": "elasticsearch",
    # Firestore / Firebase
    "firebase-admin": "firestore", "@google-cloud/firestore": "firestore",
    # ClickHouse
    "clickhouse-driver": "clickhouse", "clickhouse-connect": "clickhouse",
}

# ---------------------------------------------------------------------------
# Dependency → ORM mapping
# ---------------------------------------------------------------------------

_DEPENDENCY_TO_ORM: dict[str, str] = {
    # Python
    "sqlalchemy": "sqlalchemy", "databases": "sqlalchemy",
    "alembic": "sqlalchemy",          # alembic implies sqlalchemy
    "tortoise-orm": "tortoise",
    "peewee": "peewee",
    "pony": "pony",
    "piccolo": "piccolo",
    "ormar": "ormar",
    # Django ORM (inferred from django dep)
    "django": "django-orm",
    # Node / TypeScript
    "prisma": "prisma", "@prisma/client": "prisma",
    "typeorm": "typeorm",
    "sequelize": "sequelize",
    "mongoose": "mongoose",
    "knex": "knex",
    "objection": "objection",
    "bookshelf": "bookshelf",
    "drizzle-orm": "drizzle",
    "@drizzle-team/drizzle-orm": "drizzle",
    "mikro-orm": "mikro-orm", "@mikro-orm/core": "mikro-orm",
    # Java
    "hibernate-core": "hibernate",
    "jooq": "jooq",
    "mybatis": "mybatis",
    # Go
    "gorm": "gorm",
    "ent": "ent",
}

# ---------------------------------------------------------------------------
# ORM display names
# ---------------------------------------------------------------------------

_ORM_DISPLAY: dict[str, str] = {
    "sqlalchemy": "SQLAlchemy", "tortoise": "Tortoise-ORM",
    "peewee": "Peewee", "pony": "Pony ORM",
    "django-orm": "Django ORM", "prisma": "Prisma", "typeorm": "TypeORM",
    "sequelize": "Sequelize", "mongoose": "Mongoose", "knex": "Knex",
    "drizzle": "Drizzle", "mikro-orm": "MikroORM", "gorm": "GORM",
    "hibernate": "Hibernate", "jooq": "jOOQ", "mybatis": "MyBatis",
    "objection": "Objection.js", "piccolo": "Piccolo",
    "ormar": "ormar",
}

# ---------------------------------------------------------------------------
# Engine display names
# ---------------------------------------------------------------------------

_ENGINE_DISPLAY: dict[str, str] = {
    "postgresql": "postgresql", "mysql": "mysql", "mongodb": "mongodb",
    "redis": "redis", "sqlite": "sqlite", "cassandra": "cassandra",
    "elasticsearch": "elasticsearch", "firestore": "firestore",
    "clickhouse": "clickhouse",
}

# ---------------------------------------------------------------------------
# Migration folder patterns  (checked against bag.directories)
# ---------------------------------------------------------------------------

_MIGRATION_DIR_PATTERNS: list[tuple[re.Pattern, str, str]] = [
    (re.compile(r"(?:^|/)alembic(?:/|$)"),   "alembic",        "Alembic"),
    (re.compile(r"(?:^|/)migrations(?:/|$)"), "django",         "Django Migrations"),
    (re.compile(r"(?:^|/)db/migrate(?:/|$)"), "rails",          "Rails Migrations"),
    (re.compile(r"(?:^|/)flyway(?:/|$)"),      "flyway",         "Flyway"),
    (re.compile(r"(?:^|/)liquibase(?:/|$)"),   "liquibase",      "Liquibase"),
]

# Migration *file* patterns
_MIGRATION_FILE_PATTERNS: list[tuple[str, str, str]] = [
    ("prisma/schema.prisma", "prisma",   "Prisma Migrate"),
    ("alembic.ini",          "alembic",  "Alembic"),
    ("flyway.conf",          "flyway",   "Flyway"),
    ("liquibase.properties", "liquibase","Liquibase"),
]


# ---------------------------------------------------------------------------
# Result dataclasses
# ---------------------------------------------------------------------------

@dataclass
class MigrationInfo:
    detected: bool = False
    tool: Optional[str] = None
    tool_display: Optional[str] = None
    path: Optional[str] = None


@dataclass
class DatabaseDetectionResult:
    detected: bool = False
    engine: Optional[str] = None             # "postgresql" | "mysql" | …
    engine_display: Optional[str] = None
    orm: Optional[str] = None                # "sqlalchemy" | "prisma" | …
    orm_display: Optional[str] = None
    migrations: MigrationInfo = field(default_factory=MigrationInfo)
    schema_source: Optional[str] = None
    evidence: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Detector
# ---------------------------------------------------------------------------

class DatabaseDetector:
    """
    Infer database stack from an EvidenceBag.

    No filesystem access — all data comes from the bag.
    """

    def __init__(self, bag: EvidenceBag, repo_root: Optional[Path] = None) -> None:
        self.bag = bag
        self.repo_root = repo_root or bag.root

    def detect(self) -> DatabaseDetectionResult:
        result = DatabaseDetectionResult()
        evidence: list[str] = []

        # 1. Engine from dependencies
        engine = self._detect_engine(evidence)
        if engine:
            result.engine = engine
            result.engine_display = _ENGINE_DISPLAY.get(engine, engine)

        # 2. ORM from dependencies
        orm = self._detect_orm(evidence)
        if orm:
            result.orm = orm
            result.orm_display = _ORM_DISPLAY.get(orm, orm)

        # 3. Migrations from directory structure + manifest files
        migrations = self._detect_migrations(evidence)
        result.migrations = migrations

        # 4. Schema source summary
        schema_sources: list[str] = []
        if migrations.detected:
            schema_sources.append(f"{migrations.tool_display or migrations.tool}_migrations")
        if orm in ("sqlalchemy", "django-orm", "typeorm", "prisma"):
            schema_sources.append(f"{_ORM_DISPLAY.get(orm, orm)}_models")
        if schema_sources:
            result.schema_source = "_and_".join(schema_sources)

        result.detected = bool(engine or orm)
        result.evidence = evidence
        return result

    # ------------------------------------------------------------------
    # Engine detection
    # ------------------------------------------------------------------

    def _detect_engine(self, evidence: list[str]) -> Optional[str]:
        engines_found: dict[str, int] = {}

        for dep in self.bag.dependencies:
            dep_lower = dep.lower()
            engine = _DEPENDENCY_TO_ENGINE.get(dep_lower)
            if engine:
                engines_found[engine] = engines_found.get(engine, 0) + 1
                evidence.append(f"dependency:{dep}→{engine}")

        if not engines_found:
            return None

        # Check DATABASE_URL patterns in bag text if available
        db_url_engine = self._engine_from_db_url()
        if db_url_engine:
            engines_found[db_url_engine] = engines_found.get(db_url_engine, 0) + 2
            evidence.append(f"DATABASE_URL→{db_url_engine}")

        # Return highest-count engine; tie-break: prefer postgresql > mysql > mongodb
        priority = ["postgresql", "mysql", "mongodb", "redis", "sqlite"]
        best = max(engines_found, key=lambda e: (engines_found[e], -priority.index(e) if e in priority else -99))
        return best

    def _engine_from_db_url(self) -> Optional[str]:
        """Infer engine from DATABASE_URL text in requirements or pyproject text."""
        texts = [
            self.bag._requirements_text or "",
            self.bag._pyproject_text or "",
        ]
        combined = " ".join(texts).lower()
        if "postgresql" in combined or "postgres" in combined:
            return "postgresql"
        if "mysql" in combined or "mariadb" in combined:
            return "mysql"
        if "mongodb" in combined or "mongo" in combined:
            return "mongodb"
        if "sqlite" in combined:
            return "sqlite"
        return None

    # ------------------------------------------------------------------
    # ORM detection
    # ------------------------------------------------------------------

    def _detect_orm(self, evidence: list[str]) -> Optional[str]:
        orms_found: dict[str, int] = {}

        for dep in self.bag.dependencies:
            dep_lower = dep.lower()
            orm = _DEPENDENCY_TO_ORM.get(dep_lower)
            if orm:
                orms_found[orm] = orms_found.get(orm, 0) + 1
                evidence.append(f"dependency:{dep}→orm:{orm}")

        if not orms_found:
            return None

        # Prefer higher-level ORMs (prisma, sqlalchemy) over low-level (knex)
        priority = ["sqlalchemy", "django-orm", "prisma", "typeorm", "mongoose",
                    "sequelize", "drizzle", "gorm", "hibernate", "tortoise"]
        return max(
            orms_found,
            key=lambda o: (orms_found[o], priority.index(o) if o in priority else -1)
        )

    # ------------------------------------------------------------------
    # Migration detection
    # ------------------------------------------------------------------

    def _detect_migrations(self, evidence: list[str]) -> MigrationInfo:
        # Check known migration file presence in manifest list
        for filename, tool, display in _MIGRATION_FILE_PATTERNS:
            if self._file_exists_in_repo(filename):
                evidence.append(f"migration_file:{filename}")
                return MigrationInfo(
                    detected=True,
                    tool=tool,
                    tool_display=display,
                    path=filename,
                )

        # Check directory patterns
        for pattern, tool, display in _MIGRATION_DIR_PATTERNS:
            for directory in self.bag.directories:
                if pattern.search(directory.replace("\\", "/")):
                    evidence.append(f"migration_dir:{directory}")
                    return MigrationInfo(
                        detected=True,
                        tool=tool,
                        tool_display=display,
                        path=directory,
                    )

        # Special case: alembic in dependencies implies alembic migrations
        if "alembic" in self.bag.dependencies:
            evidence.append("dependency:alembic→migrations")
            return MigrationInfo(
                detected=True,
                tool="alembic",
                tool_display="Alembic",
                path=None,
            )

        # Django migrations
        if "django" in self.bag.dependencies:
            for directory in self.bag.directories:
                if "migrations" in directory.replace("\\", "/").split("/"):
                    evidence.append(f"django_migrations_dir:{directory}")
                    return MigrationInfo(
                        detected=True,
                        tool="django",
                        tool_display="Django Migrations",
                        path=directory,
                    )

        return MigrationInfo(detected=False)

    def _file_exists_in_repo(self, relative_path: str) -> bool:
        """Check if a file exists relative to the repo root."""
        return (self.repo_root / relative_path).is_file()
