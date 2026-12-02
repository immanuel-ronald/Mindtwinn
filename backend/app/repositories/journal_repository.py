from uuid import UUID
from sqlalchemy import or_, String
from sqlalchemy.orm import Session

from app.models.journal import JournalEntry


class JournalRepository:

    @staticmethod
    def create(db: Session, entry: JournalEntry) -> JournalEntry:
        db.add(entry)
        db.commit()
        db.refresh(entry)
        return entry

    @staticmethod
    def get_by_id(db: Session, journal_id: UUID) -> JournalEntry | None:
        return db.query(JournalEntry).filter(JournalEntry.id == journal_id).first()

    @staticmethod
    def get_user_entries(
        db: Session,
        user_id: UUID,
        skip: int = 0,
        limit: int = 20
    ) -> list[JournalEntry]:
        return (
            db.query(JournalEntry)
            .filter(JournalEntry.user_id == user_id)
            .order_by(JournalEntry.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    @staticmethod
    def update(
        db: Session,
        db_entry: JournalEntry,
        update_data: dict
    ) -> JournalEntry:
        for key, value in update_data.items():
            if value is not None:
                setattr(db_entry, key, value)
        db.commit()
        db.refresh(db_entry)
        return db_entry

    @staticmethod
    def delete(db: Session, db_entry: JournalEntry) -> None:
        db.delete(db_entry)
        db.commit()

    @staticmethod
    def search(
        db: Session,
        user_id: UUID,
        query: str | None = None,
        tag: str | None = None,
        skip: int = 0,
        limit: int = 20
    ) -> list[JournalEntry]:
        db_query = db.query(JournalEntry).filter(JournalEntry.user_id == user_id)

        if query:
            search_pattern = f"%{query}%"
            db_query = db_query.filter(
                or_(
                    JournalEntry.title.ilike(search_pattern),
                    JournalEntry.content.ilike(search_pattern)
                )
            )

        if tag:
            # Cast tags JSON array to String for generic JSON searching across DB backends
            db_query = db_query.filter(JournalEntry.tags.cast(String).ilike(f"%{tag}%"))

        return (
            db_query
            .order_by(JournalEntry.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    @staticmethod
    def recent_entries(
        db: Session,
        user_id: UUID,
        limit: int = 5
    ) -> list[JournalEntry]:
        return (
            db.query(JournalEntry)
            .filter(JournalEntry.user_id == user_id)
            .order_by(JournalEntry.created_at.desc())
            .limit(limit)
            .all()
        )
