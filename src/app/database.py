"""Database migration helpers and CLI commands (Alembic / Flask-Migrate)."""
from pathlib import Path

import click
import flask_migrate
import sqlalchemy as sa

from .errors import ValidationError
from .extensions import db
from .models import Room
from .seed import seed_catalog, seed_sample_data

INITIAL_REVISION = "0001_initial_schema"


def upgrade_database(app=None):
    """Bring the database schema up to date with Alembic migrations.

    - Fresh database: runs ``flask_migrate.upgrade()`` from scratch.
    - Managed database (has ``alembic_version``): applies any pending migrations.
    - Legacy pre-migration database (tables created earlier with ``db.create_all()``):
      ensures baseline tables exist, stamps the initial revision without touching data,
      then upgrades to head.
    """
    ctx = app.app_context() if app is not None else None
    if ctx is not None:
        ctx.push()
    try:
        inspector = sa.inspect(db.engine)
        existing_tables = set(inspector.get_table_names())
        model_tables = set(db.metadata.tables.keys())

        if "alembic_version" in existing_tables or existing_tables.isdisjoint(model_tables):
            flask_migrate.upgrade()
            return "upgraded"

        db.create_all()
        flask_migrate.stamp(revision=INITIAL_REVISION)
        flask_migrate.upgrade()
        return "stamped_and_upgraded"
    finally:
        if ctx is not None:
            ctx.pop()


def prepare_database(app):
    """Run migrations and optionally initialize an empty demo room catalog."""
    with app.app_context():
        outcome = upgrade_database()
        # Deactivated rooms still count. Never repopulate an admin-managed catalog.
        if app.config["SEED_DEMO_ROOMS"] and db.session.scalar(sa.select(Room.id).limit(1)) is None:
            _, _, count = seed_catalog()
            app.logger.info("Initialized demo catalog with %d rooms", count)
        return outcome


def register_db_commands(app):
    @app.cli.command("db-upgrade")
    def db_upgrade_command():
        """Apply Alembic migrations, safely adopting legacy pre-migration databases."""
        outcome = prepare_database(app)
        click.echo(f"Database schema ready ({outcome}).")

    @app.cli.command("seed-data")
    @click.option(
        "--source",
        type=click.Choice(["both", "csv", "json"], case_sensitive=False),
        default="both",
        show_default=True,
        help="Built-in sample dataset to import.",
    )
    @click.option(
        "--file",
        "file_path",
        type=click.Path(exists=True, dir_okay=False, path_type=Path),
        default=None,
        help="Optional custom CSV or JSON file instead of the built-in samples.",
    )
    def seed_data_command(source, file_path):
        """Seed sample rooms, equipment, room types, and academic activities."""
        try:
            summary = seed_sample_data(source=source.lower(), file_path=file_path)
        except ValidationError as err:
            detail = "; ".join(f"{field}: {msg}" for field, msg in err.errors.items())
            raise click.ClickException(detail) from err

        click.echo(
            f"Seeded catalog (room_types=+{summary.room_types_created}, "
            f"equipment=+{summary.equipment_created}, rooms=+{summary.rooms_created}) "
            f"and activities (created={summary.activities_created}, "
            f"updated={summary.activities_updated}, failed={summary.activities_failed})."
        )
