"""PostgreSQL member store (SQLite works too, for tests). Same behaviour as InMemoryStore: health facts only with
consent, withdrawing consent deletes them, erasure removes everything about a member."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, String, Text, create_engine, delete, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from companion.platform.memory import KINDS, NEEDS_CONSENT, Fact
from companion.platform.runtime import Profile


class Base(DeclarativeBase):
    pass


class MemberRow(Base):
    __tablename__ = "members"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    country: Mapped[str] = mapped_column(String(2))
    language: Mapped[str] = mapped_column(String(2))
    plan: Mapped[str] = mapped_column(String(16))
    consent_health: Mapped[bool] = mapped_column(Boolean, default=False)


class FactRow(Base):
    __tablename__ = "memory_facts"
    member_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    kind: Mapped[str] = mapped_column(String(16), primary_key=True)
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class TurnRow(Base):
    __tablename__ = "turns"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    member_id: Mapped[str] = mapped_column(String(64), index=True)
    channel: Mapped[str] = mapped_column(String(8))
    skills: Mapped[str] = mapped_column(Text)
    red_flag: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SqlStore:
    def __init__(self, url: str) -> None:
        self.engine: Engine = create_engine(url, future=True)
        with self.engine.begin() as conn:
            if conn.dialect.name == "postgresql":
                # Several workers start at once; one creates the tables while the others wait.
                conn.execute(text("SELECT pg_advisory_xact_lock(724001)"))
            Base.metadata.create_all(conn)

    # profile ------------------------------------------------------------------------------------------------
    def upsert_member(self, p: Profile) -> None:
        with Session(self.engine) as s, s.begin():
            row = s.get(MemberRow, p.member)
            if row is None:
                s.add(MemberRow(id=p.member, country=p.country, language=p.language, plan=p.plan, consent_health=False))
            else:
                row.country, row.language, row.plan = p.country, p.language, p.plan

    def profile(self, member: str) -> Profile | None:
        with Session(self.engine) as s:
            row = s.get(MemberRow, member)
            return None if row is None else Profile(row.id, row.country, row.language, row.plan)

    # MemoryStore --------------------------------------------------------------------------------------------
    def set_consent(self, member: str, health: bool) -> None:
        with Session(self.engine) as s, s.begin():
            row = s.get(MemberRow, member)
            if row is None:
                raise KeyError(member)
            row.consent_health = health
            if not health:
                s.execute(delete(FactRow).where(FactRow.member_id == member, FactRow.kind.in_(NEEDS_CONSENT)))

    def consent(self, member: str) -> bool:
        with Session(self.engine) as s:
            row = s.get(MemberRow, member)
            return bool(row and row.consent_health)

    def remember(self, member: str, fact: Fact) -> bool:
        if fact.kind not in KINDS:
            raise ValueError(f"unknown memory kind {fact.kind!r}")
        if fact.kind in NEEDS_CONSENT and not self.consent(member):
            return False
        with Session(self.engine) as s, s.begin():
            row = s.get(FactRow, (member, fact.kind, fact.key))
            now = datetime.now(UTC)
            if row is None:
                s.add(FactRow(member_id=member, kind=fact.kind, key=fact.key, value=fact.value, updated_at=now))
            else:
                row.value, row.updated_at = fact.value, now
        return True

    def recall(self, member: str, kinds: tuple[str, ...]) -> list[Fact]:
        with Session(self.engine) as s:
            rows = s.scalars(select(FactRow).where(FactRow.member_id == member, FactRow.kind.in_(kinds))).all()
            return [Fact(r.kind, r.key, r.value) for r in rows]

    def erase(self, member: str) -> None:
        with Session(self.engine) as s, s.begin():
            s.execute(delete(FactRow).where(FactRow.member_id == member))
            s.execute(delete(TurnRow).where(TurnRow.member_id == member))
            s.execute(delete(MemberRow).where(MemberRow.id == member))

    # audit --------------------------------------------------------------------------------------------------
    def log_turn(self, member: str, channel: str, skills: list[str], red_flag: bool) -> None:
        with Session(self.engine) as s, s.begin():
            s.add(TurnRow(member_id=member, channel=channel, skills=",".join(skills), red_flag=red_flag, created_at=datetime.now(UTC)))

    def turns(self, member: str) -> int:
        with Session(self.engine) as s:
            return len(s.scalars(select(TurnRow.id).where(TurnRow.member_id == member)).all())
