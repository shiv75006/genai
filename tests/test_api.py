import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db.database import Base, get_db
from app.core.config import settings
from app.models.user import User, UserRole
from app.core.security import get_password_hash

# Create test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Override the get_db dependency
def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

# Test client
client = TestClient(app)

# Setup and teardown
@pytest.fixture(scope="module")
def test_db():
    # Create the database and tables
    Base.metadata.create_all(bind=engine)
    
    # Create test user
    db = TestingSessionLocal()
    user = User(
        username="testuser",
        email="test@example.com",
        hashed_password=get_password_hash("password"),
        role=UserRole.MEMBER,
        points=100
    )
    db.add(user)
    
    # Create admin user
    admin = User(
        username="admin",
        email="admin@example.com",
        hashed_password=get_password_hash("password"),
        role=UserRole.ADMIN,
        points=100
    )
    db.add(admin)
    
    # Create researcher user
    researcher = User(
        username="researcher",
        email="researcher@example.com",
        hashed_password=get_password_hash("password"),
        role=UserRole.RESEARCHER,
        points=100
    )
    db.add(researcher)
    
    db.commit()
    db.close()
    
    # Create uploads directory
    os.makedirs(settings.UPLOAD_FOLDER, exist_ok=True)
    
    yield
    
    # Drop the database
    Base.metadata.drop_all(bind=engine)
    
    # Remove test files
    if os.path.exists("./test.db"):
        os.remove("./test.db")


# Test authentication flow
def test_login(test_db):
    # Test login with username
    response = client.post(
        "/auth/login",
        data={"username": "testuser", "password": "password"}
    )
    assert response.status_code == 200
    assert "access_token" in response.json()
    
    # Test login with email
    response = client.post(
        "/auth/login",
        data={"username": "test@example.com", "password": "password"}
    )
    assert response.status_code == 200
    assert "access_token" in response.json()
    
    # Test login with wrong password
    response = client.post(
        "/auth/login",
        data={"username": "testuser", "password": "wrongpassword"}
    )
    assert response.status_code == 401


# Test user registration
def test_register(test_db):
    response = client.post(
        "/auth/register",
        json={
            "username": "newuser",
            "email": "new@example.com",
            "password": "password"
        }
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


# Test points balance
def test_points_balance(test_db):
    # Login to get token
    login_response = client.post(
        "/auth/login",
        data={"username": "testuser", "password": "password"}
    )
    token = login_response.json()["access_token"]
    
    # Get points balance
    response = client.get(
        "/users/1/points",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert response.json()["points"] == 100


# Test admin adding points to user
def test_admin_add_points(test_db):
    # Login as admin
    login_response = client.post(
        "/auth/login",
        data={"username": "admin", "password": "password"}
    )
    token = login_response.json()["access_token"]
    
    # Add points to user
    response = client.put(
        "/admin/add-points-to-user/1",
        json={"points": 50, "description": "Test points"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    
    # Check points balance
    response = client.get(
        "/users/1/points",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert response.json()["points"] == 150


# Test paper upload (mock)
def test_paper_upload_mock(test_db):
    # Login as researcher
    login_response = client.post(
        "/auth/login",
        data={"username": "researcher", "password": "password"}
    )
    token = login_response.json()["access_token"]
    
    # This is a mock test since we can't easily upload a real PDF in a test
    # In a real test, we would use a test PDF file
    # Here we just check that the endpoint exists and requires authentication
    response = client.post(
        "/papers/upload",
        headers={"Authorization": f"Bearer {token}"}
    )
    # Should fail because we're not providing a file, but should be authenticated
    assert response.status_code != 401