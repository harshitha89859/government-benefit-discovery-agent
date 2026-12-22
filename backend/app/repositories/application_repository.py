from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.models.citizen_application import CitizenApplication
from app.models.scheme_application_form import SchemeApplicationForm


class ApplicationRepository:
    """SQLAlchemy repository for scheme application forms and citizen application drafts."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_form_by_scheme_id(self, scheme_id: UUID) -> SchemeApplicationForm | None:
        return (
            self.db.query(SchemeApplicationForm)
            .options(
                joinedload(SchemeApplicationForm.fields),
                joinedload(SchemeApplicationForm.scheme),
            )
            .filter(
                SchemeApplicationForm.scheme_id == scheme_id,
                SchemeApplicationForm.is_active.is_(True),
            )
            .first()
        )

    def list_active_forms(self) -> list[SchemeApplicationForm]:
        return (
            self.db.query(SchemeApplicationForm)
            .options(
                joinedload(SchemeApplicationForm.fields),
                joinedload(SchemeApplicationForm.scheme),
            )
            .filter(SchemeApplicationForm.is_active.is_(True))
            .all()
        )

    def save_form(self, form: SchemeApplicationForm) -> SchemeApplicationForm:
        self.db.add(form)
        self.db.commit()
        self.db.refresh(form)
        return self.get_form_by_scheme_id(form.scheme_id) or form

    def create_application(self, app_obj: CitizenApplication) -> CitizenApplication:
        self.db.add(app_obj)
        self.db.commit()
        self.db.refresh(app_obj)
        return self.get_application_by_id_and_user(app_obj.id, app_obj.user_id) or app_obj

    def save_application(self, app_obj: CitizenApplication) -> CitizenApplication:
        self.db.add(app_obj)
        self.db.commit()
        self.db.refresh(app_obj)
        return self.get_application_by_id_and_user(app_obj.id, app_obj.user_id) or app_obj

    def get_application_by_id_and_user(
        self,
        application_id: UUID,
        user_id: UUID,
    ) -> CitizenApplication | None:
        return (
            self.db.query(CitizenApplication)
            .options(
                joinedload(CitizenApplication.scheme),
                joinedload(CitizenApplication.form).joinedload(SchemeApplicationForm.fields),
            )
            .filter(
                CitizenApplication.id == application_id,
                CitizenApplication.user_id == user_id,
            )
            .first()
        )

    def get_latest_draft_for_scheme_and_user(
        self,
        scheme_id: UUID,
        user_id: UUID,
    ) -> CitizenApplication | None:
        return (
            self.db.query(CitizenApplication)
            .options(
                joinedload(CitizenApplication.scheme),
                joinedload(CitizenApplication.form).joinedload(SchemeApplicationForm.fields),
            )
            .filter(
                CitizenApplication.scheme_id == scheme_id,
                CitizenApplication.user_id == user_id,
                CitizenApplication.status != "CONFIRMED",
            )
            .order_by(CitizenApplication.updated_at.desc())
            .first()
        )

    def list_applications_by_user(self, user_id: UUID) -> list[CitizenApplication]:
        return (
            self.db.query(CitizenApplication)
            .options(
                joinedload(CitizenApplication.scheme),
                joinedload(CitizenApplication.form),
            )
            .filter(CitizenApplication.user_id == user_id)
            .order_by(CitizenApplication.updated_at.desc())
            .all()
        )

    def delete_application(self, app_obj: CitizenApplication) -> None:
        self.db.delete(app_obj)
        self.db.commit()
