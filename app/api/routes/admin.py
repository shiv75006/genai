from typing import Any, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin
from app.db.database import get_db
from app.models.user import User, UserRole
from app.models.points import PointsUsage, PointsPurpose
from app.schemas.user import User as UserSchema, UserAdminUpdate, AddPoints
from app.schemas.points import PointsUsage as PointsUsageSchema

router = APIRouter()


@router.get("/users", response_model=List[UserSchema])
def get_users(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
) -> Any:
    """
    Retrieve users. Only accessible to admins.
    """
    users = db.query(User).offset(skip).limit(limit).all()
    return users


@router.put("/users/{user_id}", response_model=UserSchema)
def update_user_role(
    user_id: int,
    user_in: UserAdminUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
) -> Any:
    """
    Update a user's role. Only accessible to admins.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Update user role if provided
    if user_in.role is not None:
        user.role = user_in.role
    
    db.commit()
    db.refresh(user)
    
    return user


@router.put("/add-points-to-user/{user_id}", response_model=PointsUsageSchema)
def add_points_to_user(
    user_id: int,
    points_in: AddPoints,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
) -> Any:
    """
    Add points to a user. Only accessible to admins.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Update user points
    user.points += points_in.points
    
    # Create points transaction
    points_transaction = PointsUsage(
        user_id=user.id,
        purpose=PointsPurpose.ADMIN_CREDIT,
        credited=points_in.points,
        debited=0,
        balance=user.points,
        description=points_in.description or "Admin credit"
    )
    
    db.add(points_transaction)
    db.commit()
    db.refresh(points_transaction)
    
    return points_transaction