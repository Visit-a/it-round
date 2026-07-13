from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_create_room():
    #Тест 1: Создание комнаты
    response = client.post("/rooms", json={
        "name": "Тестовая комната",
        "capacity": 10,
        "equipment": "проектор, доска"
    })
    assert response.status_code == 200
    assert response.json()["name"] == "Тестовая комната"
    assert response.json()["capacity"] == 10

def test_get_rooms():
    #Тест 2: Получение списка комнат
    client.post("/rooms", json={
        "name": "Комната для списка",
        "capacity": 5,
        "equipment": "доска"
    })
    response = client.get("/rooms")
    assert response.status_code == 200
    assert len(response.json()) > 0

def test_booking_conflict():
    #Тест 3: Запрет двойного бронирования
    room = client.post("/rooms", json={
        "name": "Комната для конфликта",
        "capacity": 5,
        "equipment": "монитор"
    }).json()
    client.post("/bookings", json={
        "room_id": room["id"],
        "start_time": "2026-07-13T10:00:00",
        "end_time": "2026-07-13T11:00:00",
        "user_name": "Иван"
    })
    response = client.post("/bookings", json={
        "room_id": room["id"],
        "start_time": "2026-07-13T10:30:00",
        "end_time": "2026-07-13T11:30:00",
        "user_name": "Петр"
    })
    assert response.status_code == 409
    assert "занята" in response.json()["detail"]

def test_room_not_found():
    #Тест 4: Комната не найдена
    response = client.get("/rooms/999")
    assert response.status_code == 404
    assert "не найдена" in response.json()["detail"]

def test_cancel_booking():
    #Тест 5: Отмена бронирования
    room = client.post("/rooms", json={
        "name": "Комната для отмены",
        "capacity": 3,
        "equipment": "доска"
    }).json()
    booking = client.post("/bookings", json={
        "room_id": room["id"],
        "start_time": "2026-07-13T12:00:00",
        "end_time": "2026-07-13T13:00:00",
        "user_name": "Мария"
    }).json()
    response = client.delete(f"/bookings/{booking['id']}")
    assert response.status_code == 200
    assert response.json()["message"] == "Бронирование отменено"