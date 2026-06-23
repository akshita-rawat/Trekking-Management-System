from flask import Flask
from config import Config
from models import db, User
from werkzeug.security import generate_password_hash

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

with app.app_context():
    db.create_all()

    admin = User.query.filter_by(
        email="admin@trek.com"
    ).first()

    if not admin:
        hashed_pw = generate_password_hash(
            "admin123",
            method="pbkdf2:sha256"
        )

        admin = User(
            name="Admin",
            email="admin@trek.com",
            password=hashed_pw,
            role="Admin"
        )

        db.session.add(admin)
        db.session.commit()

        print("Admin user created successfully!")

@app.route("/")
def home():
    return "Trekking Management Application Running"


if __name__ == "__main__":
    app.run(debug=True)