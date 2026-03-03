"""
인증 라우터 - 로그인/로그아웃/사원 등록
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.mapping import Employee
from app.schemas.daou import EmployeeCreate, EmployeeResponse, TokenResponse
from app.utils.auth import verify_password, get_password_hash, create_access_token, get_current_admin

router = APIRouter(prefix="/auth", tags=["인증"])


@router.post("/login", response_model=TokenResponse, summary="로그인")
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    employee = db.query(Employee).filter(
        Employee.employee_id == form_data.username,
        Employee.is_active == True,
    ).first()

    if not employee or not verify_password(form_data.password, employee.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="사원번호 또는 비밀번호가 올바르지 않습니다.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token({"sub": employee.employee_id})
    return {
        "access_token": token,
        "token_type": "bearer",
        "employee": employee,
    }


@router.post("/register", response_model=EmployeeResponse, status_code=201, summary="사원 등록 (관리자 전용)")
def register_employee(
    employee_in: EmployeeCreate,
    db: Session = Depends(get_db),
    _: Employee = Depends(get_current_admin),
):
    existing = db.query(Employee).filter(Employee.employee_id == employee_in.employee_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="이미 등록된 사원번호입니다.")

    employee = Employee(
        employee_id=employee_in.employee_id,
        name=employee_in.name,
        email=employee_in.email,
        department=employee_in.department,
        daou_user_id=employee_in.daou_user_id,
        is_admin=employee_in.is_admin,
        hashed_password=get_password_hash(employee_in.password),
    )
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return employee


@router.post("/init-admin", response_model=EmployeeResponse, status_code=201, summary="최초 관리자 계정 생성")
def init_admin(employee_in: EmployeeCreate, db: Session = Depends(get_db)):
    """운영 서버 최초 실행 시 관리자 계정 생성. 이미 관리자가 있으면 불가."""
    admin_exists = db.query(Employee).filter(Employee.is_admin == True).first()
    if admin_exists:
        raise HTTPException(status_code=400, detail="이미 관리자 계정이 존재합니다.")

    employee = Employee(
        employee_id=employee_in.employee_id,
        name=employee_in.name,
        email=employee_in.email,
        department=employee_in.department,
        daou_user_id=employee_in.daou_user_id,
        is_admin=True,
        hashed_password=get_password_hash(employee_in.password),
    )
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return employee
