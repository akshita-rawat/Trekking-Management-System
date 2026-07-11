from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(100),
        nullable=False
    )

    email = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    password = db.Column(
        db.String(255),
        nullable=False
    )

    role = db.Column(
        db.String(20),
        nullable=False
    )

    status = db.Column(
        db.String(20),
        default="Active"
    )

    bookings = db.relationship(
        'Booking',
        backref='user',
        lazy=True
    )

    def __repr__(self):
        return f"<User {self.email}>"


class Trek(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    trek_name = db.Column(
        db.String(100),
        nullable=False
    )

    difficulty = db.Column(
        db.String(50)
    )

    location = db.Column(
        db.String(100)
    )

    duration = db.Column(
        db.Integer
    )

    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)

    available_slots = db.Column(
        db.Integer
    )

    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)

    status = db.Column(
        db.String(20),
        default="Open"
    )

    staff_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id')
    
    )
    staff = db.relationship("User")
    
    assigned_staff = db.relationship(
        'User',
        foreign_keys=[staff_id]
    )

    bookings = db.relationship(
        'Booking',
        backref='trek',
        lazy=True
    )
    

    def __repr__(self):
        return f"<Trek {self.trek_name}>"


class Booking(db.Model):
    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    trek_id = db.Column(
        db.Integer,
        db.ForeignKey('trek.id'),
        nullable=False
    )

    booking_status = db.Column(
        db.String(20),
        default="Booked"
    )

    payment_status = db.Column(
        db.String(20),
        default="Pending"
    )

    booking_date = db.Column(
        db.DateTime,
        server_default=db.func.now()
    )

    def __repr__(self):
        return f"<Booking {self.id}>"


class StaffProfile(db.Model):
    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        unique=True
    )

    phone = db.Column(
        db.String(20)
    )

    experience = db.Column(
        db.String(100)
    )

    user = db.relationship(
        'User',
        backref='staff_profile'
    )

    def __repr__(self):
        return f"<StaffProfile {self.user_id}>"