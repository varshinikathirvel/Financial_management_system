# Finance Data Processing and Access Control Backend

This project is a FastAPI backend for a finance dashboard system.

## Features

- user management
- login with JWT token
- role-based access control
- financial record CRUD
- dashboard summary API
- soft delete for users and records
- SQLite by default for easy local setup

## Roles

- `viewer`
  - can view dashboard summary
- `analyst`
  - can view records
  - can view dashboard summary
- `admin`
  - can manage users
  - can create, update, delete records
  - can view records and dashboard summary

## Project Files

- `fastapi/main.py` - app entrypoint
- `fastapi/database.py` - database setup
- `fastapi/models.py` - SQLAlchemy models
- `fastapi/schema.py` - request and response schemas
- `fastapi/user.py` - login and user APIs
- `fastapi/records.py` - record APIs and dashboard summary
- `fastapi/oauth.py` - JWT helper functions
- `fastapi/utils.py` - password hashing helpers

## Setup

1. Create and activate a virtual environment
2. Install dependencies

```bash
pip install fastapi uvicorn sqlalchemy python-jose passlib python-multipart email-validator psycopg2-binary
```

3. Run the app

```bash
uvicorn main:app --reload --app-dir fastapi
```

4. Open docs

```text
http://127.0.0.1:8000/docs
```

## Database

- Default database:

```text
sqlite:///./finance.db
```

- You can also use a custom database by setting:

```text
DATABASE_URL
```

## API List

1. `POST /users/` - create user
2. `GET /users/` - get all users
3. `GET /users/{user_id}` - get user by id
4. `PUT /users/{user_id}` - update user
5. `DELETE /users/{user_id}` - delete user
6. `POST /records/` - create record
7. `GET /records/` - get all records
8. `GET /records/{record_id}` - get record by id
9. `PUT /records/{record_id}` - update record
10. `DELETE /records/{record_id}` - delete record
11. `POST /login` - login
12. `GET /records/dashboard/summary` - dashboard summary

## Notes

- The first created user must be an admin.
- After the first admin is created, only admin users can create more users.
- Deleted users and records are soft deleted using `isdeleted` and `isactive`.

## Deploy On Render

This project includes [render.yaml](/c:/Users/sushma/Downloads/fastapi/render.yaml) for Render deployment.

### Option 1: Deploy with Blueprint

1. Push the project to GitHub
2. In Render, choose `New +`
3. Select `Blueprint`
4. Connect your GitHub repository
5. Render will read `render.yaml`
6. It will create:
   - one Python web service
   - one PostgreSQL database
7. Click deploy

### Start Command Used

```bash
uvicorn main:app --host 0.0.0.0 --port $PORT --app-dir fastapi
```

### Important

- On Render, PostgreSQL will be used through `DATABASE_URL`
- Locally, the app still uses SQLite by default
