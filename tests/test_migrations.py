import flask_migrate
import sqlalchemy as sa

from app import create_app
from app.config import DevelopmentConfig
from app.database import INITIAL_REVISION, upgrade_database
from app.extensions import db
from app.models import RoomType


def _make_file_app(monkeypatch, tmp_path, name="mig.db"):
    db_file = tmp_path / name
    monkeypatch.setattr(DevelopmentConfig, "SQLALCHEMY_DATABASE_URI", f"sqlite:///{db_file}")
    return create_app("development")


def test_development_app_does_not_auto_create_tables(monkeypatch, tmp_path):
    app = _make_file_app(monkeypatch, tmp_path, "empty.db")
    with app.app_context():
        try:
            assert app.config["AUTO_CREATE_TABLES"] is False
            assert sa.inspect(db.engine).get_table_names() == []
        finally:
            db.session.remove()
            db.engine.dispose()


def test_upgrade_downgrade_and_reupgrade_fresh_database(monkeypatch, tmp_path):
    app = _make_file_app(monkeypatch, tmp_path, "fresh.db")
    expected_tables = set(db.metadata.tables.keys())

    try:
        outcome = upgrade_database(app)
        assert outcome == "upgraded"

        with app.app_context():
            tables = set(sa.inspect(db.engine).get_table_names())
            assert expected_tables.issubset(tables)
            assert "alembic_version" in tables

            version = db.session.execute(
                sa.text("SELECT version_num FROM alembic_version")
            ).scalar_one()
            assert version == INITIAL_REVISION

            assert upgrade_database() == "upgraded"

            flask_migrate.downgrade(revision="base")
            remaining = set(sa.inspect(db.engine).get_table_names())
            assert expected_tables.isdisjoint(remaining)

        assert upgrade_database(app) == "upgraded"
        with app.app_context():
            assert expected_tables.issubset(set(sa.inspect(db.engine).get_table_names()))
    finally:
        with app.app_context():
            db.session.remove()
            db.engine.dispose()


def test_upgrade_adopts_legacy_database_without_data_loss(monkeypatch, tmp_path):
    app = _make_file_app(monkeypatch, tmp_path, "legacy.db")

    try:
        with app.app_context():
            db.create_all()
            db.session.add(RoomType(name="legacy_hall", description="Pre-migration row"))
            db.session.commit()
            assert "alembic_version" not in sa.inspect(db.engine).get_table_names()

        outcome = upgrade_database(app)
        assert outcome == "stamped_and_upgraded"

        with app.app_context():
            version = db.session.execute(
                sa.text("SELECT version_num FROM alembic_version")
            ).scalar_one()
            assert version == INITIAL_REVISION

            preserved = db.session.scalar(
                sa.select(RoomType).where(RoomType.name == "legacy_hall")
            )
            assert preserved is not None
            assert preserved.description == "Pre-migration row"
    finally:
        with app.app_context():
            db.session.remove()
            db.engine.dispose()


def test_db_upgrade_cli_command(monkeypatch, tmp_path):
    app = _make_file_app(monkeypatch, tmp_path, "cli.db")

    try:
        runner = app.test_cli_runner()
        result = runner.invoke(args=["db-upgrade"])
        assert result.exit_code == 0
        assert "Database schema ready (upgraded)." in result.output

        with app.app_context():
            assert set(db.metadata.tables.keys()).issubset(
                set(sa.inspect(db.engine).get_table_names())
            )
    finally:
        with app.app_context():
            db.session.remove()
            db.engine.dispose()
