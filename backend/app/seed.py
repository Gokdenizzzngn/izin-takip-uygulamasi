"""Idempotent demo data seed. Run with: python -m app.seed

Seeds demo users (every role, varied seniority) and Turkish public holidays for 2026-2027.
Sample requests are added in a later phase, once working-day calculation exists.
"""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import SessionLocal
from app.models import PublicHoliday, Role, User
from app.security import hash_password

# Religious holiday dates: Diyanet calendar as reported in the press (verified 2026-12-07).
# Half-day "arife" eves are intentionally not listed (SPEC §5.2: counted as full workdays).
PUBLIC_HOLIDAYS: list[tuple[date, str]] = [
    # 2026
    (date(2026, 1, 1), "Yılbaşı"),
    (date(2026, 3, 20), "Ramazan Bayramı 1. Gün"),
    (date(2026, 3, 21), "Ramazan Bayramı 2. Gün"),
    (date(2026, 3, 22), "Ramazan Bayramı 3. Gün"),
    (date(2026, 4, 23), "Ulusal Egemenlik ve Çocuk Bayramı"),
    (date(2026, 5, 1), "Emek ve Dayanışma Günü"),
    (date(2026, 5, 19), "Atatürk'ü Anma, Gençlik ve Spor Bayramı"),
    (date(2026, 5, 27), "Kurban Bayramı 1. Gün"),
    (date(2026, 5, 28), "Kurban Bayramı 2. Gün"),
    (date(2026, 5, 29), "Kurban Bayramı 3. Gün"),
    (date(2026, 5, 30), "Kurban Bayramı 4. Gün"),
    (date(2026, 7, 15), "Demokrasi ve Milli Birlik Günü"),
    (date(2026, 8, 30), "Zafer Bayramı"),
    (date(2026, 10, 29), "Cumhuriyet Bayramı"),
    # 2027
    (date(2027, 1, 1), "Yılbaşı"),
    (date(2027, 3, 9), "Ramazan Bayramı 1. Gün"),
    (date(2027, 3, 10), "Ramazan Bayramı 2. Gün"),
    (date(2027, 3, 11), "Ramazan Bayramı 3. Gün"),
    (date(2027, 4, 23), "Ulusal Egemenlik ve Çocuk Bayramı"),
    (date(2027, 5, 1), "Emek ve Dayanışma Günü"),
    (date(2027, 5, 16), "Kurban Bayramı 1. Gün"),
    (date(2027, 5, 17), "Kurban Bayramı 2. Gün"),
    (date(2027, 5, 18), "Kurban Bayramı 3. Gün"),
    (date(2027, 5, 19), "Kurban Bayramı 4. Gün / Atatürk'ü Anma, Gençlik ve Spor Bayramı"),
    (date(2027, 7, 15), "Demokrasi ve Milli Birlik Günü"),
    (date(2027, 8, 30), "Zafer Bayramı"),
    (date(2027, 10, 29), "Cumhuriyet Bayramı"),
]

# (email, full_name, role, hire_date, manager_email)
DEMO_USERS: list[tuple[str, str, Role, date, str | None]] = [
    ("ik@example.com", "Ayşe Yılmaz", Role.HR, date(2015, 3, 2), None),
    ("ik2@example.com", "Burak Koç", Role.HR, date(2021, 9, 13), None),
    ("yonetici1@example.com", "Mehmet Kaya", Role.MANAGER, date(2012, 4, 16), None),
    ("yonetici2@example.com", "Zeynep Demir", Role.MANAGER, date(2019, 2, 4), None),
    (
        "calisan1@example.com",
        "Ali Çelik",
        Role.EMPLOYEE,
        date(2023, 6, 15),
        "yonetici1@example.com",
    ),
    (
        "calisan2@example.com",
        "Elif Şahin",
        Role.EMPLOYEE,
        date(2020, 1, 10),
        "yonetici1@example.com",
    ),
    (
        "calisan3@example.com",
        "Can Arslan",
        Role.EMPLOYEE,
        date(2010, 9, 1),
        "yonetici2@example.com",
    ),
    (
        "calisan4@example.com",
        "Deniz Aydın",
        Role.EMPLOYEE,
        date(2026, 5, 4),
        "yonetici2@example.com",
    ),
]


def seed_holidays(db: Session) -> int:
    existing = set(db.scalars(select(PublicHoliday.date)))
    new = [PublicHoliday(date=d, name=n) for d, n in PUBLIC_HOLIDAYS if d not in existing]
    db.add_all(new)
    return len(new)


def seed_users(db: Session, password: str) -> int:
    by_email = {u.email: u for u in db.scalars(select(User))}
    password_hash = hash_password(password)
    created = 0
    for email, full_name, role, hire_date, _ in DEMO_USERS:
        if email not in by_email:
            user = User(
                email=email,
                full_name=full_name,
                role=role,
                hire_date=hire_date,
                password_hash=password_hash,
            )
            db.add(user)
            by_email[email] = user
            created += 1
    db.flush()
    for email, *_, manager_email in DEMO_USERS:
        if manager_email and by_email[email].manager_id is None:
            by_email[email].manager_id = by_email[manager_email].id
    return created


def run() -> None:
    with SessionLocal() as db:
        users = seed_users(db, get_settings().seed_password)
        holidays = seed_holidays(db)
        db.commit()
    print(f"Seed complete: {users} users, {holidays} holidays created.")


if __name__ == "__main__":
    run()
