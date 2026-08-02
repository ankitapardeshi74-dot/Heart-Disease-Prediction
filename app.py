from flask import Flask, render_template, request, redirect, session
import mysql.connector
import hashlib
import pandas as pd
import joblib
import os

from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet


app = Flask(__name__)

app.secret_key = "heart_secret_key"


# LOAD ML MODEL

model = joblib.load("KNN_heart.pkl")

scaler = joblib.load("scaler.pkl")

expected_columns = joblib.load("columns.pkl")


# DATABASE


# def get_db():

#     mysql.connector.connect(
#     host="localhost",
#     user="root",
#     password="Ankii@17",
#     database="heart_db"
# )


def get_db():
    try:
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="Ankii@17",
            database="heart_db"
        )
    except:
        return None

# PASSWORD HASH


def hash_password(password):

    return hashlib.sha256(
        password.encode()
    ).hexdigest()


# REGISTER


@app.route("/register", methods=["GET","POST"])
def register():

    if request.method=="POST":

        username = request.form["username"]

        password = hash_password(
            request.form["password"]
        )

        full_name = request.form["full_name"]
        email = request.form["email"]
        phone = request.form["phone"]
        age = request.form["age"]
        gender = request.form["gender"]
        address = request.form["address"]


        con = get_db()
        cur = con.cursor()


        # Check duplicate username
        cur.execute(
            "SELECT * FROM users WHERE username=%s",
            (username,)
        )

        user = cur.fetchone()


        if user:
            con.close()
            return "Username already exists. Please register with another email."


        # Insert user
        cur.execute(

        """
        INSERT INTO users
        (
        username,
        password,
        full_name,
        email,
        phone,
        age,
        gender,
        address
        )

        VALUES
        (%s,%s,%s,%s,%s,%s,%s,%s)

        """,

        (
        username,
        password,
        full_name,
        email,
        phone,
        age,
        gender,
        address
        )

        )


        con.commit()
        con.close()


        return redirect("/")


    return render_template("register.html")

@app.route("/",methods=["GET","POST"])

def login():


    if request.method=="POST":


        username=request.form["username"]

        password=hash_password(
            request.form["password"]
        )


        con=get_db()

        cur=con.cursor()


        cur.execute(

        """
        SELECT *
        FROM users
        WHERE username=%s
        AND password=%s
        """,

        (username,password)

        )


        user=cur.fetchone()


        con.close()



        if user:


            session["username"]=username


            return redirect("/home")



    return render_template("login.html")


# HOME

@app.route("/home")

def home():

    return render_template("home.html")


# PDF REPORT

def generate_pdf(username,result,risk,diet,precaution):


    if not os.path.exists("reports"):

        os.makedirs("reports")
    path="reports/"+username+"_report.pdf"
    pdf=SimpleDocTemplate(path)
    style=getSampleStyleSheet()
    content=f"""

Heart Disease Prediction Report


Patient:

{username}


Prediction:

{result}


Risk:

{risk}%


Diet Recommendation:

{diet}


Precautions:

{precaution}

"""



    pdf.build(

    [

    Paragraph(
        content,
        style["Normal"]
    )

    ]

    )



    return path


# PREDICTION


@app.route("/predict",methods=["GET","POST"])

def predict():


    if "username" not in session:

        return redirect("/")



    result=None

    risk=None

    diet=None

    precaution=None

    report=None




    if request.method=="POST":



        age=int(request.form.get("age",0))

        bp=int(request.form.get("bp",0))

        cholesterol=int(
            request.form.get("cholesterol",0)
        )


        maxhr=int(
            request.form.get("maxhr",0)
        )



        sex=request.form["sex"]

        chest=request.form["chest"]

        fasting=int(
            request.form.get("fasting",0)
        )


        ecg=request.form["ecg"]

        angina=request.form["angina"]


        oldpeak=float(
            request.form.get("oldpeak",0)
        )


        slope=request.form["slope"]





        data={


        "Age":age,

        "RestingBP":bp,

        "Cholesterol":cholesterol,

        "FastingBS":fasting,

        "MaxHR":maxhr,

        "Oldpeak":oldpeak,


        "Sex_"+sex:1,

        "ChestPainType_"+chest:1,

        "RestingECG_"+ecg:1,

        "ExerciseAngina_"+angina:1,

        "ST_Slope_"+slope:1


        }





        df=pd.DataFrame([data])



        df=df.reindex(

        columns=expected_columns,

        fill_value=0

        )



        scaled=scaler.transform(df)



        prediction=model.predict(scaled)



        if prediction[0]==1:


            result="High Risk Heart Disease"

            risk=100


            diet="""

Eat fruits and vegetables

Low salt food

Avoid fried food

Eat whole grains

Include nuts and fish

"""


            precaution="""

Exercise 30 minutes daily

Control blood pressure

Maintain weight

Avoid smoking

Regular cholesterol check

"""

        else:


            result="Low Risk Heart Disease"

            risk=0


            diet="""

Continue balanced diet

Drink enough water

Eat fresh vegetables

Avoid excess oily food

"""


            precaution="""

Regular health checkup

Exercise daily

Sleep properly

Manage stress

"""

        report=generate_pdf(

        session["username"],

        result,

        risk,

        diet,

        precaution

        )

        # SAVE HISTORY
        con=get_db()

        cur=con.cursor()



        cur.execute(

        """

        INSERT INTO history

        (
        username,
        age,
        gender,
        chest_pain,
        resting_bp,
        cholesterol,
        risk_percentage,
        prediction
        )


        VALUES(%s,%s,%s,%s,%s,%s,%s,%s)

        """,

        (

        session["username"],

        age,

        sex,

        chest,

        bp,

        cholesterol,

        risk,

        result

        )

        )

        con.commit()

        con.close()

    return render_template(

    "index.html",

    result=result,

    risk=risk,

    diet=diet,

    precaution=precaution,

    report=report

    )

# CHATBOT

@app.route("/chatbot",methods=["POST"])

def chatbot():


    msg=request.json["message"].lower()



    if "bp" in msg:


        reply="""

Control BP:

• Reduce salt

• Exercise daily

• Drink water

• Check BP regularly

"""



    elif "cholesterol" in msg:


        reply="""

Reduce cholesterol:

• Avoid oily food

• Eat oats

• Eat fruits

• Maintain weight

"""



    elif "diet" in msg:


        reply="""

Heart diet:

• Fruits

• Vegetables

• Whole grains

• Nuts

"""



    else:


        reply="""

Maintain healthy lifestyle.

Exercise regularly.

Avoid smoking.

Regular checkup.

"""



    return {

    "reply":reply

    }

#Profile page

@app.route("/profile")
def profile():

    if "username" not in session:
        return redirect("/")


    con = get_db()
    cur = con.cursor(dictionary=True)


    cur.execute(
        """
        SELECT 
            username,
            full_name,
            email,
            phone,
            age,
            gender,
            address

        FROM users

        WHERE username=%s
        """,
        (session["username"],)
    )


    user = cur.fetchone()


    con.close()


    return render_template(
        "profile.html",
        user=user
    )
@app.route("/edit_profile", methods=["GET","POST"])
def edit_profile():

    if "username" not in session:
        return redirect("/")


    con=get_db()
    cur=con.cursor(dictionary=True)


    if request.method=="POST":

        name=request.form["full_name"]
        email=request.form["email"]
        phone=request.form["phone"]
        age=request.form["age"]
        gender=request.form["gender"]
        address=request.form["address"]


        cur.execute(
        """
        UPDATE users

        SET 
        full_name=%s,
        email=%s,
        phone=%s,
        age=%s,
        gender=%s,
        address=%s

        WHERE username=%s

        """,
        (
        name,
        email,
        phone,
        age,
        gender,
        address,
        session["username"]
        )
        )


        con.commit()

        return redirect("/profile")



    cur.execute(
    """
    SELECT * FROM users
    WHERE username=%s

    """,
    (session["username"],)
    )


    user=cur.fetchone()


    con.close()


    return render_template(
        "edit_profile.html",
        user=user
    )

# HISTORY

@app.route("/history")
def history():


    if "username" not in session:

        return redirect("/login")



    con=get_db()

    cur=con.cursor(dictionary=True)



    cur.execute(

    """
    SELECT *

    FROM history

    WHERE username=%s

    """,

    (session["username"],)

    )



    data=cur.fetchall()


    con.close()



    return render_template(

        "history.html",

        data=data

    )

# LOGOUT
@app.route("/logout")

def logout():


    session.clear()


    return redirect("/")
if __name__=="__main__":


    app.run(debug=True)