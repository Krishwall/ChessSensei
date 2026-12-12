
import uuid

from app.database import Base
from app.models import User, Player


def test_user_model_registration():
    assert "users" in Base.metadata.tables


def test_player_model_registration():
    assert "players" in Base.metadata.tables


def test_user_primary_key_is_uuid():
    column = User.__table__.c.id

    assert column.primary_key
    assert column.type.python_type is uuid.UUID


def test_player_foreign_key():
    column = Player.__table__.c.user_id

    assert len(column.foreign_keys) == 1
    assert column.foreign_keys.pop().target_fullname == "users.id"


def test_player_uniqueness_constraint():
    constraints = Player.__table__.constraints

    assert any(
        constraint.name == "uq_player_user_platform_username"
        for constraint in constraints
    )
