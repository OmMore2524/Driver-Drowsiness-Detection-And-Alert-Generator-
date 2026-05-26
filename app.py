from flask import Flask, render_template, Response, request, redirect
from detection import generate_frames
import csv
import os

app = Flask(__name__)

@app.route('/')
def index():
    return render_template("index.html")

@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/live")
def live():
    return render_template("live.html")

@app.route("/video_feed")
def video_feed():
    return Response(generate_frames(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")



@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        message = request.form.get("message")

        file_exists = os.path.isfile("messages.csv")

        with open("messages.csv", "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)

            # Write header only once
            if not file_exists:
                writer.writerow(["Name", "Email", "Message"])

            writer.writerow([name, email, message])

        return redirect("/contact")  # page refresh

    return render_template("contact.html")


@app.route("/submit_contact", methods=["POST"])
def submit_contact():
    name = request.form["name"]
    email = request.form["email"]
    message = request.form["message"]

    import csv
    with open("messages.csv", "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([name, email, message])

    return render_template("contact.html", success=True)



if __name__ == "__main__":
    app.run(debug=True, port=5001)
