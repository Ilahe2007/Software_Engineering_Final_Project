"""Database migration helpers and CLI commands (Alembic / Flask-Migrate)."""
import click
import flask_migrate
import sqlalchemy as sa

from .extensions import db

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


def register_db_commands(app):
    @app.cli.command("db-upgrade")
    def db_upgrade_command():
        """Apply Alembic migrations, safely adopting legacy pre-migration databases."""
        outcome = upgrade_database()
        click.echo(f"Database schema ready ({outcome}).")
