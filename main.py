from fastapi import FastAPI, HTTPException, status, Request
from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime


app = FastAPI(
    title="API Quản lý Tài sản Thiết bị Công nghệ"
)


assets = [
    {"id": 1, "serial_number": "SN-MAC-01", "model": "MacBook Pro M3", "stock_available": 5, "status": "READY"},
    {"id": 2, "serial_number": "SN-DELL-02", "model": "Dell UltraSharp 27", "stock_available": 10, "status": "READY"},
    {"id": 3, "serial_number": "SN-THINK-03", "model": "ThinkPad X1 Carbon", "stock_available": 0, "status": "REPAIRING"}
]


allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]


class AssetRequestDTO(BaseModel):
    serial_number: str
    model: str = Field(..., min_length=2, max_length=255)
    stock_available: int = Field(..., ge=0)
    status: str


class AllocationRequestDTO(BaseModel):
    asset_id: int
    employee_email: str
    allocated_quantity: int = Field(..., gt=0)
    start_date: str
    duration_months: int = Field(..., ge=1, le=12)


class APIResponseDTO(BaseModel):
    statusCode: int
    message: str
    data: Optional[Any]
    error: Optional[Any]
    timeStamp: str
    path: str


def notice_success(statusCode: int, message: str, data: Any, error: Any, request: Request):
    return APIResponseDTO(
        statusCode=statusCode,
        message=message,
        data=data,
        error=error,
        timeStamp=datetime.now().isoformat(),
        path=request.url.path
    )


@app.post("/assets", tags=["Assets"], response_model=APIResponseDTO)
def create_asset(asset: AssetRequestDTO, request: Request):
    for a in assets:
        if a["serial_number"].lower() == asset.serial_number.lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Serial number không được trùng"
            )

    if asset.status.upper() not in ("READY", "ALLOCATED", "REPAIRING", "SCRAPPED"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Status không hợp lệ"
        )

    new_id = len(assets) + 1

    new_asset = {
        "id": new_id,
        "serial_number": asset.serial_number,
        "model": asset.model,
        "stock_available": asset.stock_available,
        "status": asset.status.upper()
    }

    assets.append(new_asset)
    return notice_success(
        201, 
        "Tạo tài sản thành công", 
        new_asset, 
        None, 
        request
    )


# @app.get("/assets", tags=["Assets"])
# def get_assets(
#     request: Request,
#     keyword: Optional[str] = None,
#     status: Optional[str] = None,
#     min_stock: Optional[int] = None
# ):
#     new_ass = []
#     for a in assets:
#         if keyword is not None:
#             if keyword.lower() not in a["serial_number"].lower() and keyword.lower() not in a["model"].lower():
#                 continue

#         if status is not None:
#             if a["status"] != status.upper():
#                 continue

#         if min_stock is not None:
#             if a["stock_available"] < min_stock:
#                 continue

#         new_ass.append(a)
#     return notice_success(
#         200, 
#         "Lấy thành công", 
#         new_ass,
#         None, 
#         request)


@app.get("/assets/{asset_id}", tags=["Assets"])
def get_asset_by_id(asset_id: int, request: Request):
    asset = next((a for a in assets if a["id"] == asset_id), None)
    if asset is None:
        raise HTTPException(404, "Asset not found")
    return notice_success(200, "Lấy thành công", asset, None, request)


@app.put("/assets/{asset_id}", tags=["Assets"])
def update_asset(asset_id: int, asset: AssetRequestDTO, request: Request):
    for a in assets:
        if a["id"] != asset_id and a["serial_number"].lower() == asset.serial_number.lower():
            raise HTTPException(409, "Serial number không được trùng")

    found_ass = next((a for a in assets if a["id"] == asset_id), None)
    if found_ass is None:
        raise HTTPException(404, "Asset not found")

    if asset.status.upper() not in ("READY", "ALLOCATED", "REPAIRING", "SCRAPPED"):
        raise HTTPException(400, "Status không hợp lệ")

    found_ass["serial_number"] = asset.serial_number
    found_ass["model"] = asset.model
    found_ass["stock_available"] = asset.stock_available
    found_ass["status"] = asset.status.upper()

    return notice_success(
        200, 
        "Cập nhật thành công", 
        found_ass,
        None, 
        request)


@app.delete("/assets/{asset_id}", tags=["Assets"])
def delete_asset(asset_id: int, request: Request):
    found_ass = next((a for a in assets if a["id"] == asset_id), None)

    if found_ass is None:
        raise HTTPException(404, "Asset not found")

    assets.remove(found_ass)
    return notice_success(200, "Xóa thành công", found_ass, None, request)


def is_valid_email(email: str) -> bool:
    if "@" not in email:
        return False

    parts = email.split("@")
    if len(parts) != 2:
        return False

    local, domain = parts

    if local == "" or domain == "":
        return False

    if "." not in domain:
        return False

    return True


@app.post("/allocations", tags=["Allocations"], response_model=APIResponseDTO)
def create_allocation(allocation: AllocationRequestDTO, request: Request):

    asset = next((a for a in assets if a["id"] == allocation.asset_id), None)

    if asset is None:
        raise HTTPException(404, "Asset not found")

    if asset["status"] != "READY":
        raise HTTPException(400, "Asset không ở trạng thái READY")

    if not is_valid_email(allocation.employee_email):
        raise HTTPException(400, "Email không hợp lệ")

    if allocation.allocated_quantity > asset["stock_available"]:
        raise HTTPException(400, "Vượt quá số lượng tồn kho")

    new_id = len(allocations) + 1

    new_allocation = {
        "id": new_id,
        "asset_id": allocation.asset_id,
        "employee_email": allocation.employee_email,
        "allocated_quantity": allocation.allocated_quantity,
        "start_date": allocation.start_date,
        "duration_months": allocation.duration_months
    }

    allocations.append(new_allocation)
    asset["stock_available"] -= allocation.allocated_quantity
    return notice_success(201, "Cấp phát thành công", new_allocation, None, request)


@app.get("/allocations", tags=["Allocations"], response_model=APIResponseDTO)
def get_allocations(request: Request):
    return notice_success(200, "Lấy danh sách cấp phát thành công", allocations, None, request)


@app.get("/assets", tags=["Assets"])
def get_assets(
    request: Request,
    keyword: Optional[str] = None,
    status: Optional[str] = None,
    min_stock: Optional[int] = None
):

    asset_find = []

    for a in assets:
        if keyword is not None:
            if keyword.lower() not in a["serial_number"].lower() and keyword.lower() not in a["model"].lower():
                continue

        if status is not None:
            if a["status"] != status.upper():
                continue

        if min_stock is not None:
            if a["stock_available"] < min_stock:
                continue

        asset_find.append(a)
    return notice_success(
        200,
        "Lấy danh sách thiết bị thành công",
        asset_find,
        None,
        request
    )
