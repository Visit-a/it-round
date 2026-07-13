from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime
import sqlite3


#                                                       Создание приложения
app = FastAPI(title="Сириус.Аренда")


#                                                       Подключение к базе данных
def connect_db():
    connection = sqlite3.connect("app.db")
    connection.row_factory = sqlite3.Row
    return connection

#                                                       Создание таблиц при запуске
def create_tables():
    conn = connect_db()
    cursor = conn.cursor()
    
    #                                                   Таблица комнат
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS rooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            capacity INTEGER,
            equipment TEXT
        )
    """)
    
    #                                                   Таблица бронирований
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id INTEGER,
            start_time TEXT,
            end_time TEXT,
            user_name TEXT,
            status TEXT DEFAULT 'active'
        )
    """)
    
    conn.commit()
    conn.close()

create_tables()


class RoomCreate(BaseModel):
    name: str
    capacity: int
    equipment: str

class RoomResponse(BaseModel):
    id: int
    name: str
    capacity: int
    equipment: str

class BookingCreate(BaseModel):
    room_id: int
    start_time: datetime
    end_time: datetime
    user_name: str

class BookingResponse(BaseModel):
    id: int
    room_id: int
    start_time: datetime
    end_time: datetime
    user_name: str
    status: str


#                                                       Проверка, свободна ли комната
def is_room_free(room_id, start, end):
    conn = connect_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM bookings 
        WHERE room_id = ? 
        AND status = 'active'
        AND start_time < ? 
        AND end_time > ?
    """, (room_id, end, start))
    
    result = cursor.fetchone()
    conn.close()
    
    return result is None



#                                                       Создать комнату
@app.post("/rooms", response_model=RoomResponse)
def create_room(room: RoomCreate):
    conn = connect_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO rooms (name, capacity, equipment) 
        VALUES (?, ?, ?)
    """, (room.name, room.capacity, room.equipment))
    
    conn.commit()
    room_id = cursor.lastrowid
    
    cursor.execute("SELECT * FROM rooms WHERE id = ?", (room_id,))
    new_room = cursor.fetchone()
    conn.close()
    
    return dict(new_room)

#                                                       Получить список всех комнат
@app.get("/rooms", response_model=list[RoomResponse])
def get_rooms():
    conn = connect_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM rooms")
    rooms = cursor.fetchall()
    conn.close()
    
    result = []
    for room in rooms:
        result.append(dict(room))
    
    return result

#                                                       Получить комнату по ID
@app.get("/rooms/{room_id}", response_model=RoomResponse)
def get_room(room_id: int):
    conn = connect_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM rooms WHERE id = ?", (room_id,))
    room = cursor.fetchone()
    conn.close()
    
    if room is None:
        raise HTTPException(status_code=404, detail="Комната не найдена")
    
    return dict(room)

#                                                       Обновить комнату
@app.put("/rooms/{room_id}", response_model=RoomResponse)
def update_room(room_id: int, room: RoomCreate):
    conn = connect_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM rooms WHERE id = ?", (room_id,))
    existing_room = cursor.fetchone()
    
    if existing_room is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Комната не найдена")
    
    cursor.execute("""
        UPDATE rooms 
        SET name = ?, capacity = ?, equipment = ? 
        WHERE id = ?
    """, (room.name, room.capacity, room.equipment, room_id))
    
    conn.commit()
    
    cursor.execute("SELECT * FROM rooms WHERE id = ?", (room_id,))
    updated_room = cursor.fetchone()
    conn.close()
    
    return dict(updated_room)

#                                                       Удалить комнату
@app.delete("/rooms/{room_id}")
def delete_room(room_id: int):
    conn = connect_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM rooms WHERE id = ?", (room_id,))
    existing_room = cursor.fetchone()
    
    if existing_room is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Комната не найдена")
    
    cursor.execute("DELETE FROM rooms WHERE id = ?", (room_id,))
    conn.commit()
    conn.close()
    
    return {"message": "Комната удалена"}



#                                                       Создать бронирование
@app.post("/bookings", response_model=BookingResponse)
def create_booking(booking: BookingCreate):
    conn = connect_db()
    cursor = conn.cursor()
    
    #                                                   Проверяет, существует ли комната
    cursor.execute("SELECT * FROM rooms WHERE id = ?", (booking.room_id,))
    room = cursor.fetchone()
    
    if room is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Комната не найдена")
    
    start_str = booking.start_time.isoformat()
    end_str = booking.end_time.isoformat()
    
    #                                                   Проверяет, свободна ли комната
    if not is_room_free(booking.room_id, start_str, end_str):
        conn.close()
        raise HTTPException(status_code=409, detail="Комната уже занята")
    
    #                                                   Создаёт бронь
    cursor.execute("""
        INSERT INTO bookings (room_id, start_time, end_time, user_name) 
        VALUES (?, ?, ?, ?)
    """, (booking.room_id, start_str, end_str, booking.user_name))
    
    conn.commit()
    booking_id = cursor.lastrowid
    
    cursor.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,))
    new_booking = cursor.fetchone()
    conn.close()
    
    return dict(new_booking)

#                                                       Отмена брони
@app.delete("/bookings/{booking_id}")
def cancel_booking(booking_id: int):
    conn = connect_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,))
    booking = cursor.fetchone()
    
    if booking is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Бронирование не найдено")
    
    cursor.execute("""
        UPDATE bookings 
        SET status = 'cancelled' 
        WHERE id = ?
    """, (booking_id,))
    
    conn.commit()
    conn.close()
    
    return {"message": "Бронирование отменено"}

#                                                         Получить расписание комнаты на дату
@app.get("/rooms/{room_id}/bookings")
def get_room_bookings(room_id: int, date: str):
    conn = connect_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM rooms WHERE id = ?", (room_id,))
    room = cursor.fetchone()
    
    if room is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Комната не найдена")
    
    cursor.execute("""
        SELECT * FROM bookings 
        WHERE room_id = ? 
        AND date(start_time) = date(?)
        AND status = 'active'
        ORDER BY start_time
    """, (room_id, date))
    
    bookings = cursor.fetchall()
    conn.close()
    
    result = []
    for booking in bookings:
        result.append(dict(booking))
    
    return result

#                                                        поиск свободной комнаты

@app.get("/rooms/available")
def find_free_rooms(start: datetime, end: datetime, capacity: int = None):
    conn = connect_db()
    cursor = conn.cursor()
    
    start_str = start.isoformat()
    end_str = end.isoformat()
    
    if capacity is not None:
        cursor.execute("SELECT * FROM rooms WHERE capacity >= ?", (capacity,))
    else:
        cursor.execute("SELECT * FROM rooms")
    
    rooms = cursor.fetchall()
    conn.close()
    
    free_rooms = []
    for room in rooms:
        if is_room_free(room["id"], start_str, end_str):
            free_rooms.append(dict(room))
    
    return free_rooms


#                                                           Главная страница


@app.get("/")
def home():
    return {
        "message": "Добро пожаловать в Сириус.Аренда",
        "docs": "/docs",
        "redoc": "/redoc"
    }