from datetime import date, datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import Annotated

FilterText = Annotated[str, Field(min_length=1, max_length=100)]

class Filters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start_date: date | None = None
    end_date: date | None = None
    region: FilterText | None = None
    category: FilterText | None = None
    segment: FilterText | None = None

    @model_validator(mode="after")
    def ordered_dates(self):
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("start_date must be on or before end_date")
        return self

class PaginatedFilters(Filters):
    limit: int = Field(default=100, ge=1, le=1000)
    offset: int = Field(default=0, ge=0, le=1000000)

class TargetFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start_month: date | None = None
    end_month: date | None = None
    region: FilterText | None = None

    @model_validator(mode="after")
    def month_bounds(self):
        if any(x and x.day != 1 for x in (self.start_month, self.end_month)):
            raise ValueError("Both month bounds must be the first day of a month")
        if self.start_month and self.end_month and self.start_month > self.end_month:
            raise ValueError("start_month must be on or before end_month")
        return self

class Kpis(BaseModel):
    sales_lines: int
    orders: int
    customers: int
    products: int
    units_sold: int
    revenue: float
    profit: float
    profit_margin_pct: float | None
    aov: float | None
    returned_orders: int
    return_rate_pct: float | None

class Monthly(Kpis):
    month_start: date

class Region(Kpis):
    region: str

class Product(BaseModel):
    product_id: str
    product_name: str
    category: str
    subcategory: str
    sales_lines: int
    orders: int
    units_sold: int
    revenue: float
    profit: float
    profit_margin_pct: float | None

class Customer(BaseModel):
    customer_id: str
    customer_name: str
    segment: str
    orders: int
    revenue: float
    profit: float
    profit_margin_pct: float | None
    returned_orders: int
    return_rate_pct: float | None

class Discount(BaseModel):
    discount_band: str
    sales_lines: int
    revenue: float
    profit: float
    profit_margin_pct: float | None

class Target(BaseModel):
    month_start: date
    region: str
    revenue: float
    profit: float
    revenue_target: float | None
    target_source: str | None
    variance: float | None
    variance_pct: float | None
    target_achievement_pct: float | None

class Batch(BaseModel):
    batch_id: UUID
    source_name: str
    mode: str
    engine: str
    status: str
    input_rows: int
    accepted_rows: int
    rejected_rows: int
    acceptance_rate_pct: float | None
    violations: int
    duration_seconds: float | None
    started_at: datetime
    completed_at: datetime | None

class RuleFailure(BaseModel):
    batch_id: UUID
    rule_code: str
    field_name: str
    violations: int
    failed_rows: int

class ScenarioInput(Filters):
    reduction_pct: Annotated[float, Field(ge=0, le=100, allow_inf_nan=False)]

class Scenario(BaseModel):
    reduction_pct: float
    sales_lines: int
    base_revenue: float
    base_profit: float
    base_margin_pct: float | None
    incremental_revenue: float
    incremental_profit: float
    projected_revenue: float
    projected_profit: float
    projected_margin_pct: float | None
    assumption: str

class Options(BaseModel):
    regions: list[str]
    categories: list[str]
    segments: list[str]
    min_date: date | None
    max_date: date | None

class Health(BaseModel):
    status: str
    database: str
    phase3_views: bool
