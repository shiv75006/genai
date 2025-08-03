# Research Papers Platform API

A complete backend for a research paper platform with authentication, document management, and intelligent Q&A using LangChain RAG.

## Features

- **Authentication & User Management**
  - JWT-based authentication
  - Role-based access control (Admin, Researcher, Member)
  - User registration and login
  - Password hashing with bcrypt

- **Points System**
  - Users start with 100 points
  - Earn points by uploading papers
  - Spend points to download papers and use chat

- **Document Management**
  - Upload PDF research papers (Researchers and Admins only)
  - Download papers (costs points)
  - Search papers by title, author, tags, and date
  - Find similar papers using vector similarity

- **Intelligent Q&A with LangChain RAG**
  - Chat with papers using LangChain's RAG capabilities
  - Get answers based on paper content
  - Points-based access to chat functionality

## Tech Stack

- **Backend**: FastAPI, Uvicorn
- **Database**: PostgreSQL with PGVector extension
- **ORM**: SQLAlchemy with Alembic for migrations
- **Authentication**: JWT (python-jose), Passlib, Bcrypt
- **AI**: LangChain, OpenAI/Groq (via wrapper)
- **Testing**: Pytest

## Setup

### Prerequisites

- Python 3.8+
- PostgreSQL with PGVector extension
- Docker (optional)

### Environment Variables

Copy the `.env.example` file to `.env` and update the values:

```bash
cp .env.example .env
```

### Local Development

1. Create a virtual environment:

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run database migrations:

```bash
alembic upgrade head
```

4. Start the server:

```bash
uvicorn app.main:app --reload
```

### Docker Deployment

Build and run the Docker container:

```bash
docker build -t research-papers-api .
docker run -p 8000:8000 --env-file .env research-papers-api
```

## API Endpoints

### Authentication

- `POST /auth/register` - Register a new user
- `POST /auth/login` - Login and get JWT token
- `POST /auth/logout` - Logout (token blacklist stub)
- `POST /auth/forgot-password` - Password recovery (stub)
- `POST /auth/reset-password` - Reset password (stub)

### User Management

- `GET /users/{user_id}` - Get user profile
- `PUT /users/{user_id}` - Update user profile
- `GET /users/{user_id}/points` - Get user points balance
- `GET /users/{user_id}/points-usage` - Get user points transaction history

### Admin Controls

- `GET /admin/users` - Get all users (Admin only)
- `PUT /admin/users/{user_id}` - Update user role (Admin only)
- `PUT /admin/add-points-to-user/{user_id}` - Add points to user (Admin only)

### Papers

- `POST /papers/upload` - Upload a paper (Researcher/Admin only)
- `POST /papers/download/{paper_id}` - Download a paper (costs points)
- `GET /papers` - Search papers with filters
- `GET /papers/{paper_id}/similar` - Find similar papers

### Chat

- `POST /chat/{paper_id}` - Chat with a paper (costs points)

## Testing

Run the tests with pytest:

```bash
pytest
```

## Documentation

API documentation is available at:

- Swagger UI: `/docs`
- ReDoc: `/redoc`

## License

MIT