from typing import Annotated

import openai

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, StringConstraints
if __package__:
    from .catalog import CatalogResult, catalog_workflow
    from .utils import (
        DescriptionConnectionError, DescriptionNotConfigured, DescriptionTimeout,
        DescriptionUnavailable, generate_description,
    )
else:
    from catalog import CatalogResult, catalog_workflow
    from utils import (
        DescriptionConnectionError, DescriptionNotConfigured, DescriptionTimeout,
        DescriptionUnavailable, generate_description,
    )

app = FastAPI()

# Data models
class Order(BaseModel):
    product: str
    units: int = Field(gt=0)

class Product(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    notes: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)]

# Root endpoint
@app.get("/")
async def root():
    return {"message": "Welcome to FastApi_OpenAI_Integration! Use /docs to explore the API."}

# Basic GET endpoints
@app.get("/ok")
async def ok_endpoint():
    return {"message": "ok"}

@app.get("/hello")
async def hello_endpoint(name: str = "World"):
    return {"message": f"Hello, {name}!"}

# POST endpoints for orders
@app.post("/orders")
async def place_order(product: str, units: Annotated[int, Query(gt=0)]):
    return {"message": f"Order for {units} units of {product} placed successfully."}

@app.post("/orders_pydantic")
async def place_order_pydantic(order: Order):
    return {"message": f"Order for {order.units} units of {order.product} placed successfully."}

# POST endpoint for product description with OpenAI
@app.post("/product_description")
def generate_product_description(product: Product):
    description = run_with_provider_errors(
        generate_description, f"Product name: {product.name}, Notes: {product.notes}"
    )
    return {"product_description": description}


@app.post("/catalog/draft", response_model=CatalogResult)
def draft_catalog_entry(product: Product):
    return run_with_provider_errors(catalog_workflow, product.name, product.notes)


def run_with_provider_errors(operation, *args):
    try:
        return operation(*args)
    except DescriptionNotConfigured as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except DescriptionUnavailable as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    except (DescriptionTimeout, openai.APITimeoutError) as error:
        raise HTTPException(status_code=504, detail="Description provider timed out.") from error
    except (DescriptionConnectionError, openai.APIConnectionError, openai.RateLimitError,
            openai.AuthenticationError, openai.PermissionDeniedError) as error:
        raise HTTPException(status_code=503, detail="Description provider is unavailable.") from error
    except openai.APIStatusError as error:
        raise HTTPException(status_code=502, detail="Description provider rejected the request.") from error
