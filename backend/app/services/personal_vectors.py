from hashlib import sha256

from sqlalchemy import event
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.models.activity import ActivityEntry
from app.models.companion import CompanionMessage
from app.models.emotion import EmotionEntry
from app.models.goal import Goal
from app.models.habit import Habit
from app.models.intelligence import CompanionMemoryNote, PersonalMemoryVector
from app.models.journal import JournalEntry
from app.services.knowledge_index import embed


def invalidate_source(mapper, connection, source):
    connection.execute(PersonalMemoryVector.__table__.delete().where(
        PersonalMemoryVector.user_id == source.user_id,
        PersonalMemoryVector.source_type == mapper.local_table.name,
        PersonalMemoryVector.source_id == source.id,
    ))


for model in (ActivityEntry, CompanionMessage, EmotionEntry, Goal, Habit, CompanionMemoryNote, JournalEntry):
    event.listen(model, "after_delete", invalidate_source)
    event.listen(model, "after_update", invalidate_source)


def vectorize_rows(db, model, user_id, rows, fields, encoder=None):
    if not rows:
        return []
    source_type = model.__tablename__
    cached = {item.source_id: item for item in db.query(PersonalMemoryVector).filter(
        PersonalMemoryVector.user_id == user_id, PersonalMemoryVector.source_type == source_type,
        PersonalMemoryVector.source_id.in_([row.id for row in rows]),
    )}
    vectors, pending, texts = [], [], []
    version = encoder.version if encoder else "char-v1"
    for row in rows:
        text = " ".join(str(getattr(row, field.key) or "")[:1200] for field in fields)
        digest = sha256((version + ":" + text).encode()).hexdigest()
        previous = cached.get(row.id)
        if previous is not None and previous.digest == digest:
            vector = previous.embedding
        else:
            character = embed(text)
            vector = {"character": character} if encoder else character
            pending.append(dict(user_id=user_id, source_type=source_type, source_id=row.id,
                                digest=digest, embedding=vector))
            texts.append(text)
        vectors.append(vector)
    if pending:
        if encoder:
            for item, dense in zip(pending, encoder.encode(texts), strict=True):
                item["embedding"]["dense"] = dense
        insert = postgres_insert if db.bind.dialect.name == "postgresql" else sqlite_insert
        statement = insert(PersonalMemoryVector)
        db.execute(statement.on_conflict_do_update(
            index_elements=["user_id", "source_type", "source_id"],
            set_={"digest": statement.excluded.digest, "embedding": statement.excluded.embedding,
                  "updated_at": statement.excluded.updated_at},
        ), pending)
    return vectors
