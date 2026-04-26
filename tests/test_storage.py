import os
import tempfile

from app import storage


def test_save_and_dedup(tmp_path) -> None:
    db = str(tmp_path / "test.db")
    storage.init_db(db)

    assert storage.recent_lead_for_user(db, 42) is False
    lead_id = storage.save_lead(
        db,
        tg_user_id=42,
        tg_username="ivan",
        full_name="Иван",
        phone="+79991234567",
        inquiry="нужен бот",
    )
    assert lead_id > 0
    assert storage.recent_lead_for_user(db, 42) is True
    assert storage.recent_lead_for_user(db, 99) is False


def test_mark_delivered(tmp_path) -> None:
    db = str(tmp_path / "test.db")
    storage.init_db(db)
    lead_id = storage.save_lead(
        db,
        tg_user_id=1,
        tg_username=None,
        full_name="X",
        phone="+79991234567",
        inquiry="hi there",
    )
    storage.mark_delivered(db, lead_id, "amo-123", "amocrm")
    with storage.connect(db) as conn:
        row = conn.execute("SELECT crm_id, crm_kind, delivered_at FROM leads WHERE id = ?", (lead_id,)).fetchone()
    assert row["crm_id"] == "amo-123"
    assert row["crm_kind"] == "amocrm"
    assert row["delivered_at"] is not None
