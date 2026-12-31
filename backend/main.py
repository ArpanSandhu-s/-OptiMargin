"""Run from the project root: python -m uvicorn backend.main:app."""
from typing import Annotated, Callable
from uuid import UUID
import os
from fastapi import FastAPI, Depends, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .db import get_reader
from . import queries as q
from .schemas import (Filters, PaginatedFilters, TargetFilters, Kpis, Monthly, Region, Product, Customer,
                      Discount, Target, Batch, RuleFailure, ScenarioInput, Scenario, Options, Health)

app=FastAPI(title="OptiMargin Analytics API",version="1.0.0",
    description="Read-only retail analytics, ETL audit monitoring and discount sensitivity. "
    "Revenue and profit are source-reported, not adjusted for returns. Percentage fields are percentage points.")
origins=[s.strip() for s in os.getenv("OM_CORS_ORIGINS","http://localhost:5173,http://127.0.0.1:5173").split(",") if s.strip()]
app.add_middleware(CORSMiddleware,allow_origins=origins,allow_methods=["GET","POST"],allow_headers=["Content-Type"],allow_credentials=False)

Reader=Annotated[Callable,Depends(get_reader)]
F=Annotated[Filters,Query()]
TF=Annotated[TargetFilters,Query()]
PF=Annotated[PaginatedFilters,Query()]
Limit=Annotated[int,Query(ge=1,le=1000)]
Offset=Annotated[int,Query(ge=0,le=1000000)]

@app.get("/health",response_model=Health,tags=["System"])
def health(read:Reader):
    row=read("""SELECT to_regclass('optimargin.v_sales_detail') IS NOT NULL
      AND to_regclass('optimargin.v_monthly_region') IS NOT NULL
      AND to_regclass('om_etl.v_pipeline_summary') IS NOT NULL AS ready,
      to_regclass('optimargin_analytics.v_executive_kpis') IS NOT NULL AS phase3_views""")[0]
    if not row["ready"]:
        raise HTTPException(503,"Required OptiMargin schemas/views are missing")
    return {"status":"ok","database":"connected","phase3_views":row["phase3_views"]}

@app.get("/api/v1/kpis",response_model=Kpis,tags=["Analytics"])
def kpis(f:F,read:Reader):
    return read(*q.kpis(f))[0]

@app.get("/api/v1/monthly",response_model=list[Monthly],tags=["Analytics"])
def monthly(f:F,read:Reader):
    return read(*q.monthly(f))

@app.get("/api/v1/regions",response_model=list[Region],tags=["Analytics"])
def regions(f:F,read:Reader):
    return read(*q.regions(f))

@app.get("/api/v1/products",response_model=list[Product],tags=["Analytics"],description="Sorted by lowest total profit first.")
def products(read:Reader,f:PF):
    return read(*q.products(f,f.limit,f.offset))

@app.get("/api/v1/customers",response_model=list[Customer],tags=["Analytics"],description="Sorted by highest revenue first.")
def customers(read:Reader,f:PF):
    return read(*q.customers(f,f.limit,f.offset))

@app.get("/api/v1/discounts",response_model=list[Discount],tags=["Analytics"])
def discounts(f:F,read:Reader):
    return read(*q.discounts(f))

@app.get("/api/v1/targets",response_model=list[Target],tags=["Analytics"],
         description="Whole month and region only; category and segment targets do not exist.")
def targets(f:TF,read:Reader):
    return read(*q.targets(f))

@app.get("/api/v1/data-quality",response_model=list[Batch],tags=["ETL"])
def data_quality(read:Reader,batch_id:UUID|None=None,limit:Limit=100,offset:Offset=0):
    return read(*q.data_quality(batch_id,limit,offset))

@app.get("/api/v1/rule-failures",response_model=list[RuleFailure],tags=["ETL"])
def rule_failures(read:Reader,batch_id:UUID|None=None,limit:Limit=100,offset:Offset=0):
    return read(*q.rule_failures(batch_id,limit,offset))

@app.post("/api/v1/simulate-discount",response_model=Scenario,tags=["Scenarios"])
def simulate(body:ScenarioInput,read:Reader):
    row=read(*q.scenario(body))[0]
    try:
        return q.calculate_scenario(row,body.reduction_pct)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from None

@app.get("/api/v1/filter-options",response_model=Options,tags=["System"])
def options(read:Reader):
    return read("""SELECT ARRAY(SELECT DISTINCT region FROM optimargin.v_sales_detail ORDER BY region) AS regions,
    ARRAY(SELECT DISTINCT category FROM optimargin.v_sales_detail ORDER BY category) AS categories,
    ARRAY(SELECT DISTINCT segment FROM optimargin.v_sales_detail ORDER BY segment) AS segments,
    MIN(order_date) AS min_date,MAX(order_date) AS max_date FROM optimargin.v_sales_detail""")[0]
