"""Customer management endpoints (CRUD + KYC)."""
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.customer import Customer
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.customer import CustomerCreate, CustomerOut, CustomerUpdate
from app.services.audit_service import record_audit

router = APIRouter(prefix="/customers", tags=["Customers"])

_MANAGE = require_roles(UserRole.ADMINISTRATOR, UserRole.BANK_EMPLOYEE)
_VIEW = require_roles(
    UserRole.ADMINISTRATOR, UserRole.BANK_EMPLOYEE, UserRole.FRAUD_ANALYST, UserRole.AUDITOR
)


@router.get("", response_model=list[CustomerOut])
def list_customers(
    skip: int = 0,
    limit: int = Query(default=50, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(_VIEW),
):
    return db.scalars(select(Customer).offset(skip).limit(limit)).all()


@router.post("", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(_MANAGE),
):
    if db.scalar(select(Customer).where(Customer.email == payload.email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Customer email already exists")
    if db.scalar(select(Customer).where(Customer.national_id == payload.national_id)):
        raise HTTPException(status.HTTP_409_CONFLICT, "National ID already exists")
    customer = Customer(**payload.model_dump())
    db.add(customer)
    db.commit()
    db.refresh(customer)
    record_audit(
        db, user_id=user.id, action="customer.create", entity_type="customer",
        entity_id=customer.id, ip_address=request.client.host if request.client else None,
    )
    return customer


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(customer_id: int, db: Session = Depends(get_db), _: User = Depends(_VIEW)):
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Customer not found")
    return customer


@router.put("/{customer_id}", response_model=CustomerOut)
def update_customer(
    customer_id: int,
    payload: CustomerUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(_MANAGE),
):
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Customer not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(customer, field, value)
    db.commit()
    db.refresh(customer)
    record_audit(
        db, user_id=user.id, action="customer.update", entity_type="customer",
        entity_id=customer.id, ip_address=request.client.host if request.client else None,
    )
    return customer


@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(
    customer_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.ADMINISTRATOR)),
):
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Customer not found")
    db.delete(customer)
    db.commit()
    record_audit(
        db, user_id=user.id, action="customer.delete", entity_type="customer",
        entity_id=customer_id, ip_address=request.client.host if request.client else None,
    )
