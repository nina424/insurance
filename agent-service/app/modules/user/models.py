from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, CreateAtMixin, UpdateAtMixin


class User(Base, CreateAtMixin, UpdateAtMixin):
    """保险商城用户账户。

    该表由初始化 SQL（01-init-biz-schema.sql）创建，这里只做 ORM 映射。
    映射存在的意义不仅是“能查用户”，更重要的是让 SQLAlchemy 的 metadata
    认识 users 表，从而能解析 insurance_plans.user_id 指向 users.id 的外键。
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True)
    email: Mapped[str] = mapped_column(String(160), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(
        String(30),
        default="active",
        server_default="active",
    )
