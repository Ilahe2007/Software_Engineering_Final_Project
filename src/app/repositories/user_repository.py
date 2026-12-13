"""All database access for users."""
from ..extensions import db
from ..models import User


class UserRepository:
    def get(self, user_id):
        return db.session.get(User, user_id)

    def get_by_email(self, email):
        return db.session.scalar(db.select(User).where(User.email == email.lower()))

    def search(self, text=None, role=None, active=None, limit=50, offset=0):
        """Users matching every given filter, oldest account first. Returns (total, page)."""
        query = db.select(User)
        if text:
            # % and _ are wildcards in LIKE; escape them so they match themselves.
            escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped}%"
            query = query.where(db.or_(
                User.email.ilike(pattern, escape="\\"),
                User.full_name.ilike(pattern, escape="\\"),
            ))
        if role:
            query = query.where(User.role == role)
        if active is not None:
            query = query.where(User.is_active.is_(active))
        total = db.session.scalar(db.select(db.func.count()).select_from(query.subquery()))
        page = list(db.session.scalars(query.order_by(User.id).limit(limit).offset(offset)))
        return total, page

    def count_active_admins(self):
        return db.session.scalar(
            db.select(db.func.count()).select_from(User).where(User.role == "admin", User.is_active.is_(True))
        )

    @staticmethod
    def select_active_schedule_participant_ids(user_ids):
        return db.select(User.id).where(
            User.id.in_(user_ids),
            User.is_active.is_(True),
            User.role.in_(("teacher", "student")),
        )

    def active_schedule_participant_ids(self, user_ids):
        return set(db.session.scalars(self.select_active_schedule_participant_ids(user_ids)))

    def add(self, user):
        db.session.add(user)
        db.session.commit()
        return user

    def save(self):
        db.session.commit()
