import os
import tempfile
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from web.backend.database.database import Base
from web.backend.database.models import UserSession, Conversation, Message
from web.backend.scripts.migrate_sqlite_to_postgres import copy_all


def test_copy_all_copies_rows_and_is_idempotent():
    with tempfile.TemporaryDirectory() as tmp:
        src_path = os.path.join(tmp, "src.db")
        dest_path = os.path.join(tmp, "dest.db")
        src_url = f"sqlite:///{src_path}"
        dest_url = f"sqlite:///{dest_path}"

        # Seed source
        src_engine = create_engine(src_url)
        Base.metadata.create_all(bind=src_engine)
        Session = sessionmaker(bind=src_engine)
        db = Session()
        db.add(UserSession(id="sess-1"))
        db.add(Conversation(id="conv-1", session_id="sess-1", title="hi"))
        db.add(Message(conversation_id="conv-1", role="user", content="hello"))
        db.commit()
        db.close()
        src_engine.dispose()

        counts = copy_all(src_url, dest_url)
        assert counts["sessions"] == 1
        assert counts["conversations"] == 1
        assert counts["messages"] == 1

        # Second run copies nothing new
        counts2 = copy_all(src_url, dest_url)
        assert counts2["sessions"] == 0
        assert counts2["conversations"] == 0
        assert counts2["messages"] == 0