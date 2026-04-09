from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.responses import FileResponse
import secrets
from pydantic import BaseModel, Field
from typing import List, Any
import matrix_operations
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, sessionmaker
import hashlib
from datetime import timedelta, datetime, UTC
from jose import jwt, ExpiredSignatureError, JWTError
import os


SECRET_KEY = os.getenv("SECRET_KEY", "default-fallback-secret-for-local-dev")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
DATABASE_URL = os.getenv("DATABASE_URL")

if DATABASE_URL:
    # підключення до AWS RDS
    engine = create_engine(DATABASE_URL)
else:
    # підключення до локальної бази
    engine = create_engine("sqlite:///lab_3.db", connect_args={"check_same_thread":False})

# базовий клас для створення таблиць в БД
Base = declarative_base()
# клас сесій БД
SessionLocal = sessionmaker(autoflush=False, autocommit=False, bind=engine)


class TbUserLogins(Base):
    """ Опис структури таблиці авторизації користувачів в БД """
    __tablename__ = "user_logins"

    id = Column(Integer, primary_key=True, index=True)
    login = Column(String(50), unique=True, nullable=False)
    password = Column(String(255), nullable=False)

# створення таблиці в БД
Base.metadata.create_all(engine)


def get_db():
    """Керує життєвим циклом сесії БД"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def hash_password(password: str):
    """Кодування паролю користувача (alog$hash$salt)"""
    salt = secrets.token_hex(16)
    salted = password + salt
    hash_ = hashlib.sha256(salted.encode()).hexdigest()
    return 'sha256'+'$'+f'{hash_}'+'$'+f'{salt}'


def verify_password(password: str, salt: str, stored_hash: str):
    """Перевірка паролю користувача"""
    return hashlib.sha256((password + salt).encode()).hexdigest() == stored_hash


def create_access_token(username: str, user_id: int, expires_delta: timedelta):
    """Створення JWT токену з обмеженим терміном дії"""
    expires = datetime.now(UTC) + expires_delta
    encode = {'sub': username, 'id': user_id, 'exp': expires}
    return jwt.encode(encode, SECRET_KEY, algorithm=ALGORITHM)


class UserLogin(BaseModel):
    """Схема\структура облікових даних"""
    username: str
    password: str


class MatrixData(BaseModel):
    """Схема\структура даних матриці"""
    matrix: List[List[Any]]


class TwoMatrixData(BaseModel):
    """Схема\структура даних для 2-х матриць"""
    matrix_a: List[List[Any]]
    matrix_b: List[List[Any]]


class MatrixAndScalarData(BaseModel):
    """Схема\структура даних для матриці і числка"""
    matrix: List[List[Any]]
    scalar: float

# ініціалізація додатку
app = FastAPI()


@app.get("/")
async def get_index():
    """Головна сторінка"""
    return FileResponse("index.html")


@app.post("/login")
async def login(user_login: UserLogin, db: Session = Depends(get_db)):
    """Кінцева точка входу"""
    username, password = user_login.username, user_login.password

    # пошук користувача за логіном в БД
    user = db.query(TbUserLogins).filter(TbUserLogins.login == username).first()

    # перевірка наявності користувача в базі
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # перевірка введеного паролю
    try:
        pass_parts = user.password.split('$')
        salt = pass_parts[2]
        pass_hash = pass_parts[1]
    except IndexError:
        raise HTTPException(status_code=500, detail="Password format error in DB")

    if not verify_password(password, salt, pass_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # створення токену аунтентифікації
    token = create_access_token(username, user.id, timedelta(minutes=1))

    return {"token": token}


@app.post("/register")
async def register(user_login: UserLogin, db: Session = Depends(get_db)):
    """Кінцева точка реєстрації користувача"""
    username, password = user_login.username, user_login.password

    # перевірка наявності користувача з таким самим логіном
    if db.query(TbUserLogins).filter(TbUserLogins.login == username).first():
        raise HTTPException(status_code=409, detail="User already exist")

    # додавання нового користувача
    new_user = TbUserLogins(login=username, password=hash_password(password))
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {"message": "User registered successfully"}


async def get_current_user(token: str = Header(..., alias="Authorization"), db: Session = Depends(get_db)):
    """Залежність що перевіряє наявність прав доступу у користувача до кінцевих точок"""
    try:
        # розшифровування токену
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get('sub')
        user_id = payload.get('id')

        # перевірка наявності даних
        if username is None or user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token payload")

    except ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except JWTError:
        raise HTTPException(status_code=401, detail="Could not validate token")

    # перевірка наявності користувача в БД
    user = db.query(TbUserLogins).filter(TbUserLogins.login == username, TbUserLogins.id == user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")

    return user.login


@app.post("/transpose")
async def transpose(data: MatrixData, username: str = Depends(get_current_user)):
    """Кінцева точка дії: транспонування"""
    try:
        result = matrix_operations.transpose(data.matrix)
        return {"result": result}
    except (TypeError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/determinant")
async def determinant(data: MatrixData, username: str = Depends(get_current_user)):
    """Кінцева точка дії: пошук детермінанта"""
    try:
        result = matrix_operations.determinant(data.matrix)
        return {"result": result}
    except (TypeError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/add")
async def add(data: TwoMatrixData, username: str = Depends(get_current_user)):
    """Кінцева точка дії: додавання 2-х мотриць"""
    try:
        result = matrix_operations.add(data.matrix_a, data.matrix_b)
        return {"result": result}
    except (TypeError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/multiply")
async def multiply(data: TwoMatrixData, username: str = Depends(get_current_user)):
    """Кінцева точка дії: множення 2-х матриць"""
    try:
        result = matrix_operations.multiply(data.matrix_a, data.matrix_b)
        return {"result": result}
    except (TypeError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/multiply_by_num")
async def multiply_by_num(data: MatrixAndScalarData, username: str = Depends(get_current_user)):
    """Кінцева точка дії: множення на число"""
    try:
        result = matrix_operations.multiply_by_num(data.matrix, data.scalar)
        return {"result": result}
    except (TypeError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e))

