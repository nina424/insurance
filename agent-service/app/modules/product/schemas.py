from decimal import Decimal
from pydantic import BaseModel, ConfigDict, field_validator


class ProductResponse(BaseModel):
    """保险产品响应结果"""

    # 允许从 ORM 对象(Product)直接读取属性，否则 model_validate 会报
    # "Input should be a valid dictionary or instance of ProductResponse"
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    clause_name: str
    category: str
    insurer: str
    image_url: str
    description: str
    min_premium: Decimal | None
    max_premium: Decimal | None
    target_group: str | None
    highlights: list[str]
    status: str

    @field_validator("highlights", mode="before")
    @classmethod
    def normalize_highlights(cls, v:list[str]|None) -> list[str]:
        return v or []
