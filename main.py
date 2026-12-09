from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, StrictInt
from starlette.exceptions import HTTPException as StarletteHTTPException

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app = FastAPI(title="Number Base Converter API")


class ConvertRequest(BaseModel):
    num: StrictInt = Field(..., ge=0)


def is_browser_request(request: Request) -> bool:
    accept = request.headers.get("accept", "")
    return "text/html" in accept.lower()


def not_found_response(request: Request):
    if is_browser_request(request):
        if request.url.path != "/404":
            return RedirectResponse(url="/404", status_code=303)
        return templates.TemplateResponse(
            request=request,
            name="404.html",
            status_code=404,
        )
    return JSONResponse(status_code=404, content={"error": "Not Found"})


def convert_number(num: int) -> dict:
    return {
        "decimal": num,
        "binary": format(num, "b"),
        "octal": format(num, "o"),
        "hex": format(num, "X"),
    }


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return not_found_response(request)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 404:
        return not_found_response(request)
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.get("/convert")
async def convert_get(num: Optional[str] = Query(default=None)):
    if num is None or not num.isascii() or not num.isdigit():
        raise HTTPException(status_code=404, detail="Not Found")
    return convert_number(int(num))


@app.post("/convert")
async def convert_post(payload: ConvertRequest):
    return convert_number(payload.num)


@app.get("/404", include_in_schema=False)
async def custom_404_page(request: Request):
    if is_browser_request(request):
        return templates.TemplateResponse(
            request=request,
            name="404.html",
            status_code=404,
        )
    return JSONResponse(status_code=404, content={"error": "Not Found"})
