from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from config import Config
from models import db, User, Trek, Booking
app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


with app.app_context():
    db.create_all()

    admin = User.query.filter_by(email="admin@trek.com").first()

    if not admin:
        admin = User(
            name="Admin",
            email="admin@trek.com",
            password=generate_password_hash("admin123"),
            role="Admin"
        )

        db.session.add(admin)
        db.session.commit()


@app.route("/")
def home():
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        role = request.form["role"]

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("Email already exists")
            return redirect(url_for("register"))
        if role == "Staff":
            status = "Pending"
        else:
            status = "Active"
        new_user = User(
            name=name,
            email=email,
            password=generate_password_hash(password),
            role=role,
            status=status
            )

        db.session.add(new_user)
        db.session.commit()

        flash("Registration Successful")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/book_trek/<int:trek_id>")
@login_required
def book_trek(trek_id):

    if current_user.role != "Trekker":
        flash("Only Trekkers can book treks.")
        return redirect(url_for("login"))

    trek = Trek.query.get_or_404(trek_id)

    existing_booking = Booking.query.filter_by(
        user_id=current_user.id,
        trek_id=trek.id
    ).first()

    if existing_booking:
        flash("You have already booked this trek.")
        return redirect(url_for("user_dashboard"))

    if trek.available_slots <= 0:
        flash("No slots available.")
        return redirect(url_for("user_dashboard"))

    booking = Booking(
        user_id=current_user.id,
        trek_id=trek.id,
        booking_status="Booked",
        payment_status="Pending"
    )

    trek.available_slots -= 1

    db.session.add(booking)
    db.session.commit()

    flash("Trek Booked Successfully!")

    return redirect(url_for("user_dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            if user.status == "Inactive":
                flash("Your account has been deactivated.")
                return redirect(url_for("login"))
            print("Role:", user.role)
            print("Status:", user.status)
            if user.role == "Staff" and user.status == "Pending":
                print("Pending staff detected")
                flash("Your account is waiting for Admin approval.")
                return redirect(url_for("login"))
            login_user(user)
            if user.role == "Admin":
                return redirect(url_for("admin_dashboard"))
            elif user.role == "Staff":
                return redirect(url_for("staff_dashboard"))
            else:
                return redirect(url_for("user_dashboard"))
        flash("Invalid Credentials")

    return render_template("login.html")


@app.route("/admin")
@login_required
def admin_dashboard():

    if current_user.role != "Admin":
        flash("Access Denied")
        return redirect(url_for("login"))

    search = request.args.get("search")

    if search:
        treks = Trek.query.filter(
            Trek.trek_name.ilike(f"%{search}%")
        ).all()
    else:
        treks = Trek.query.all()



    pending_staff = User.query.filter_by(
        role="Staff",
        status="Pending"
        ).all()
    
    total_users = User.query.filter_by(role="Trekker").count()
    total_staff = User.query.filter_by(role="Staff").count()
    total_treks = Trek.query.count()
    total_bookings = Booking.query.count()

    return render_template(
    "admin_dashboard.html",
    treks=treks,
    pending_staff=pending_staff,
    total_users=total_users,
    total_staff=total_staff,
    total_treks=total_treks,
    total_bookings=total_bookings
)

@app.route("/admin/bookings")
@login_required
def admin_bookings():

    if current_user.role != "Admin":
        flash("Access Denied")
        return redirect(url_for("login"))

    bookings = Booking.query.all()

    return render_template(
        "admin_bookings.html",
        bookings=bookings
    )

@app.route("/admin/users")
@login_required
def admin_users():

    if current_user.role != "Admin":
        flash("Access Denied")
        return redirect(url_for("login"))

    search = request.args.get("search")

    if search:
        users = User.query.filter(
            User.name.ilike(f"%{search}%")
        ).all()
    else:
        users = User.query.all()

    return render_template(
        "admin_users.html",
        users=users
    )
   
@app.route("/admin/deactivate_user/<int:user_id>")
@login_required
def deactivate_user(user_id):

    if current_user.role != "Admin":
        flash("Access Denied")
        return redirect(url_for("login"))

    user = User.query.get_or_404(user_id)

    # Prevent deactivating the Admin account
    if user.role == "Admin":
        flash("Admin account cannot be deactivated.")
        return redirect(url_for("admin_users"))

    user.status = "Inactive"

    db.session.commit()

    flash("User deactivated successfully.")

    return redirect(url_for("admin_users"))


@app.route("/admin/create_trek", methods=["GET", "POST"])
@login_required
def create_trek():

    if current_user.role != "Admin":
        flash("Access Denied")
        return redirect(url_for("login"))

    if request.method == "POST":
        trek = Trek(
            trek_name=request.form["trek_name"],
            difficulty=request.form["difficulty"],
            location=request.form["location"],
            duration=int(request.form["duration"]),
            start_date=datetime.strptime(
                request.form["start_date"],
                "%Y-%m-%d"
                ).date(),
            end_date=datetime.strptime(
                request.form["end_date"],
                "%Y-%m-%d"
                ).date(),
            available_slots=int(request.form["available_slots"]),
            status="Open",
            staff_id=request.form["staff_id"] or None
            )

        db.session.add(trek)
        db.session.commit()

        flash("Trek Created Successfully!")

        return redirect(url_for("admin_dashboard"))

    staff_members = User.query.filter_by(
        role="Staff",
        status="Active"
        ).all()
    return render_template(
        "create_trek.html",
        staff_members=staff_members
        )

@app.route("/admin/delete_trek/<int:trek_id>")
@login_required
def delete_trek(trek_id):

    if current_user.role != "Admin":
        flash("Access Denied")
        return redirect(url_for("login"))

    trek = Trek.query.get_or_404(trek_id)

    db.session.delete(trek)
    db.session.commit()

    flash("Trek Deleted Successfully!")

    return redirect(url_for("admin_dashboard"))

@app.route("/admin/edit_trek/<int:trek_id>", methods=["GET", "POST"])
@login_required
def edit_trek(trek_id):

    if current_user.role != "Admin":
        flash("Access Denied")
        return redirect(url_for("login"))

    trek = Trek.query.get_or_404(trek_id)

    if request.method == "POST":

        trek.trek_name = request.form["trek_name"]
        trek.location = request.form["location"]
        trek.difficulty = request.form["difficulty"]
        trek.duration = int(request.form["duration"])
        trek.available_slots = int(request.form["available_slots"])
        trek.status = request.form["status"]

        db.session.commit()

        flash("Trek Updated Successfully!")

        return redirect(url_for("admin_dashboard"))

    return render_template("edit_trek.html", trek=trek)



@app.route("/admin/approve_staff/<int:user_id>")
@login_required
def approve_staff(user_id):

    if current_user.role != "Admin":
        flash("Access Denied")
        return redirect(url_for("login"))

    staff = User.query.get_or_404(user_id)

    staff.status = "Active"

    db.session.commit()

    flash("Staff Approved Successfully!")

    return redirect(url_for("admin_dashboard"))


@app.route("/staff")
@login_required
def staff_dashboard():

    if current_user.role != "Staff":
        flash("Access Denied")
        return redirect(url_for("login"))

    assigned_treks = Trek.query.filter_by(
        staff_id=current_user.id
    ).all()

    return render_template(
        "staff_dashboard.html",
        assigned_treks=assigned_treks
    )

@app.route("/staff/update_status/<int:trek_id>/<status>")
@login_required
def update_trek_status(trek_id, status):

    if current_user.role != "Staff":
        flash("Access Denied")
        return redirect(url_for("login"))

    trek = Trek.query.get_or_404(trek_id)

    if trek.staff_id != current_user.id:
        flash("You are not assigned to this trek.")
        return redirect(url_for("staff_dashboard"))

    trek.status = status
    db.session.commit()

    flash("Trek status updated successfully!")

    return redirect(url_for("staff_dashboard"))

@app.route("/staff/increase_slots/<int:trek_id>")
@login_required
def increase_slots(trek_id):

    if current_user.role != "Staff":
        flash("Access Denied")
        return redirect(url_for("login"))

    trek = Trek.query.get_or_404(trek_id)

    if trek.staff_id != current_user.id:
        flash("You are not assigned to this trek.")
        return redirect(url_for("staff_dashboard"))

    trek.available_slots += 1
    db.session.commit()

    flash("Slots Increased Successfully!")

    return redirect(url_for("staff_dashboard"))

@app.route("/staff/decrease_slots/<int:trek_id>")
@login_required
def decrease_slots(trek_id):

    if current_user.role != "Staff":
        flash("Access Denied")
        return redirect(url_for("login"))

    trek = Trek.query.get_or_404(trek_id)

    if trek.staff_id != current_user.id:
        flash("You are not assigned to this trek.")
        return redirect(url_for("staff_dashboard"))

    if trek.available_slots > 0:
        trek.available_slots -= 1
        db.session.commit()
        flash("Slots Decreased Successfully!")
    else:
        flash("Slots cannot be less than 0.")

    return redirect(url_for("staff_dashboard"))

@app.route("/staff/update_slots/<int:trek_id>/<int:change>")
@login_required
def update_slots(trek_id, change):

    if current_user.role != "Staff":
        flash("Access Denied")
        return redirect(url_for("login"))

    trek = Trek.query.get_or_404(trek_id)

    if trek.staff_id != current_user.id:
        flash("You are not assigned to this trek.")
        return redirect(url_for("staff_dashboard"))

    new_slots = trek.available_slots + change

    if new_slots >= 0:
        trek.available_slots = new_slots
        db.session.commit()
        flash("Available slots updated!")

    return redirect(url_for("staff_dashboard"))

@app.route("/staff/bookings")
@login_required
def staff_bookings():

    if current_user.role != "Staff":
        return redirect(url_for("login"))

    bookings = Booking.query.join(Trek).filter(
        Trek.staff_id == current_user.id
    ).all()

    return render_template(
        "staff_bookings.html",
        bookings=bookings
    )

@app.route("/staff/approve_booking/<int:booking_id>")
@login_required
def approve_booking(booking_id):

    if current_user.role != "Staff":
        return redirect(url_for("login"))

    booking = Booking.query.get_or_404(booking_id)
    booking.booking_status = "Approved"

    db.session.commit()

    flash("Booking Approved!")

    return redirect(url_for("staff_bookings"))


@app.route("/staff/reject_booking/<int:booking_id>")
@login_required
def reject_booking(booking_id):

    if current_user.role != "Staff":
        return redirect(url_for("login"))

    booking = Booking.query.get_or_404(booking_id)
    booking.booking_status = "Rejected"

    db.session.commit()

    flash("Booking Rejected!")

    return redirect(url_for("staff_bookings"))


@app.route("/user")
@login_required
def user_dashboard():

    search = request.args.get("search")
    difficulty = request.args.get("difficulty")
    location = request.args.get("location")

    treks = Trek.query.filter_by(status="Open")

    if search:
        treks = treks.filter(Trek.trek_name.ilike(f"%{search}%"))

    if difficulty:
        treks = treks.filter(Trek.difficulty == difficulty)

    if location:
        treks = treks.filter(Trek.location.ilike(f"%{location}%"))

    treks = treks.all()

    return render_template(
        "user_dashboard.html",
        treks=treks
    )

@app.route("/my_bookings")
@login_required
def my_bookings():

    bookings = Booking.query.filter_by(
        user_id=current_user.id
    ).all()

    return render_template(
        "my_bookings.html",
        bookings=bookings
    )

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)