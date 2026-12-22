"""集中注册所有 ORM 模型。

作用：SQLAlchemy 的 Base.metadata 只包含“被 import 过的模型类”。
如果某个带外键的表（例如 users）从未被 import，那么引用它的外键
（insurance_plans.user_id -> users.id）就会在编译 SQL 时抛：

    NoReferencedTableError: could not find table 'users'

所以应用启动时必须先 import 本模块，保证 metadata 完整。
新增模型时，记得在这里补一行 import。
"""

from app.modules.insurance_plan.models import InsurancePlan, InsurancePlanItem  # noqa: F401
from app.modules.product.models import Product  # noqa: F401
from app.modules.user.models import User  # noqa: F401

__all__ = ["InsurancePlan", "InsurancePlanItem", "Product", "User"]
