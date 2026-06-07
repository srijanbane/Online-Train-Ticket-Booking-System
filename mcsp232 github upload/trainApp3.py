from flask import Flask, render_template, request, redirect, url_for, session
import pymysql
import pymysql.cursors
import re
from flask import send_file
import io
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

app = Flask(__name__)
app.secret_key = 'your_secret_key'

#  PyMySQL MANUAL CONNECTION 
def get_db():
    return pymysql.connect(
        host="localhost",
        user="root",
        password="12345#",     # your MySQL password
        database="geeklogin",
        cursorclass=pymysql.cursors.DictCursor
    )

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    msg = ''
    if request.method == 'POST' and 'email' in request.form and 'password' in request.form:
        email = request.form['email']
        password = request.form['password']

        db = get_db()
        cursor = db.cursor()

        cursor.execute('SELECT * FROM accounts1 WHERE email = %s AND password = %s', 
                       (email, password))
        account = cursor.fetchone()

        cursor.close()
        db.close()

        if account:
            session['loggedin'] = True
            session['email'] = account['email']
            return redirect(url_for('home'))
        else:
            msg = 'Incorrect username/password!'
            return render_template('error.html', msg=msg)

    return render_template('loginTrain.html')

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    msg = ''
    if request.method == 'POST' and 'signin' in request.form and 'psw' in request.form:
        signin1 = request.form['signin']
        psw1 = request.form['psw']

        db = get_db()
        cursor = db.cursor()

        cursor.execute('SELECT signin, psw FROM admin where signin=%s and psw=%s ',(signin1,psw1))
        account1 = cursor.fetchone()
        print(account1)

        cursor.close()
        db.close()

        if account1: 
            session['loggedin'] = True
            return redirect(url_for('adminWelcome'))
        else:
            msg = 'Incorrect username/password!'
            return render_template('error.html', msg=msg)
    return render_template('admin2.html')

@app.route('/adminLogout')
def adminLogout():

    session.pop('loggedin', None)

    return redirect(url_for('admin'))

@app.route('/adminWelcome', methods=['GET', 'POST'])
def adminWelcome():
    if 'loggedin' not in session:
        return redirect(url_for('admin'))

    if request.method == 'POST':
        data = request.form

        train_type = data['train_type']

        # local train defaults
        if train_type == "local":

            ac1 = 0
            ac2 = 0
            ac3 = 0
            sleeper = 0

            ac1_fare = 0
            ac2_fare = 0
            ac3_fare = 0
            sleeper_fare = 0

        # mail train values
        else:

            ac1 = data['ac1']
            ac2 = data['ac2']
            ac3 = data['ac3']
            sleeper = data['sleeper']

            ac1_fare = data['ac1_fare']
            ac2_fare = data['ac2_fare']
            ac3_fare = data['ac3_fare']
            sleeper_fare = data['sleeper_fare']

        avl_days_list = request.form.getlist('avl_days')
        avl_days = ",".join(avl_days_list)

        db = get_db()
        cursor = db.cursor()

        cursor.execute("""
            INSERT INTO trains
            (TrainNumber, name, from1, to1,ac1, ac2, ac3, sleeper,
             ac1_fare, ac2_fare, ac3_fare, sleeper_fare,train_type, local_fare,avl_days)
             VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""", 
            (data['TrainNumber'],
            data['name'],
            data['from1'],
            data['to1'],
            ac1,
            ac2,
            ac3,
            sleeper,
            ac1_fare,
            ac2_fare,
            ac3_fare,
            sleeper_fare,
            train_type,
            data['local_fare'],
            avl_days
        ))

        db.commit()
        cursor.close()
        db.close()

        return render_template('adminWelcome.html', msg="✅ Train added successfully")

    return render_template('adminWelcome.html')

@app.route('/adminTrainInfo', methods=['GET', 'POST'])
def adminTrainInfo():

    train_data = {}

    train_no = ''

    if request.method == 'POST':

        train_no = request.form.get('train_no')

        db = get_db()
        cursor = db.cursor()

        classes = ['ac1', 'ac2', 'ac3', 'sleeper']

        for cls in classes:

            # current available seats
            cursor.execute(f"""
                SELECT {cls}
                FROM trains
                WHERE TrainNumber = %s
            """, (train_no,))

            seat_result = cursor.fetchone()

            available_seats = 0

            if seat_result:
                available_seats = seat_result[cls]

            # last booking status
            cursor.execute("""
                SELECT status
                FROM booking
                WHERE train_no = %s
                AND class = %s
                ORDER BY id DESC
                LIMIT 1
            """, (train_no, cls))

            last_result = cursor.fetchone()

            # default values
            last_ticket = "No Bookings"
            next_ticket = "CNF"

            if last_result:

                last_ticket = last_result['status']

                #  if WL exists
                if last_ticket.startswith("WL"):

                    wl_no = int(last_ticket[2:])
                    next_ticket = f"WL{wl_no + 1:02d}"

                else:
                    next_ticket = "CNF"

            train_data[cls] = {
                'available_seats': available_seats,
                'last_ticket': last_ticket,
                'next_ticket': next_ticket
            }

        cursor.close()
        db.close()

    return render_template(
        'adminTrainInfo.html',
        train_data=train_data,
        train_no=train_no
    )
@app.route('/home')
def home():
    if 'loggedin' in session:
        return render_template('home.html', msg='Welcome, ' + session['email'])
    return redirect(url_for('login'))

# ---------- SERVING IMAGE ----------
@app.route('/image/<int:image_id>')
def serve_image(image_id):
    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        "SELECT data, mimetype, filename FROM accounts1 WHERE id = %s",
        (image_id,)
    )
    result = cursor.fetchone()

    cursor.close()
    db.close()

    if result:
        image_data = result['data']
        mimetype = result['mimetype']
        filename = result['filename']

        return send_file(
            io.BytesIO(image_data),
            mimetype=mimetype,
            download_name=filename
        )

    return "Image not found", 404
# ------------------------------------

@app.route('/logout')
def logout():
    session.pop('loggedin', None)
    session.pop('email', None)
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    msg = ''
    image_id = 2

    if request.method == 'POST' and 'email' in request.form and 'password' in request.form:
        fullname = request.form['fullname']
        email = request.form['email']
        password = request.form['password']

        file = request.files['image']
        filename = file.filename
        mimetype = file.mimetype
        image_data = file.read()

        db = get_db()
        cursor = db.cursor()

        cursor.execute('SELECT * FROM accounts1 WHERE email = %s', (email,))
        account = cursor.fetchone()

        if account:
            msg = 'Account already exists!'
        elif not re.match(r'[^@]+@[^@]+\.[^@]+', email):
            msg = 'Invalid email address!'
        elif not email or not password:
            msg = 'Please fill out the form!'
        else:
            cursor.execute('''INSERT INTO accounts1 
                (fullname, email, password, filename, data, mimetype, image_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s)''',
                (fullname, email, password, filename, image_data, mimetype, image_id)
            )
            db.commit()
            cursor.close()
            db.close()
            return redirect(url_for('login'))

        cursor.close()
        db.close()

    return render_template('register.html', msg=msg)

@app.route('/myaccount')
def myaccount():

    # user must be logged in
    if 'loggedin' not in session:
        return redirect(url_for('login'))

    db = get_db()
    cursor = db.cursor()

    # fetch logged in user details
    cursor.execute("""

        SELECT
            id,
            fullname,
            email,
            filename

        FROM accounts1

        WHERE email = %s

    """, (session['email'],))

    user = cursor.fetchone()

    cursor.close()
    db.close()

    return render_template(

        'myaccount.html',
         user=user
    )

@app.route('/localtrainRes', methods=['GET', 'POST'])
def localtrainRes():

    db = get_db()
    cursor = db.cursor()

    # local FROM stations
    cursor.execute("""
        SELECT DISTINCT from1
        FROM trains
        WHERE train_type = 'local'
    """)

    from_options = [row['from1'] for row in cursor.fetchall()]

    # local TO stations
    cursor.execute("""
        SELECT DISTINCT to1
        FROM trains
        WHERE train_type = 'local'
    """)

    to_options = [row['to1'] for row in cursor.fetchall()]

    trains = []

    if request.method == 'POST':

        selected_from = request.form.get('from1')
        selected_to = request.form.get('to1')
        selected_day = request.form.get('day1')

        cursor.execute("""

            SELECT
                TrainNumber,
                name,
                from1,
                to1,
                local_fare,
                avl_days,
                train_type

            FROM trains

            WHERE from1 = %s
            AND to1 = %s
            AND train_type = 'local'
            AND avl_days LIKE %s

        """, (

            selected_from,
            selected_to,
            f"%{selected_day}%"

        ))

        trains = cursor.fetchall()

    cursor.close()
    db.close()
    return render_template(
        'localtrainRes.html',
        from_options=from_options,
        to_options=to_options,
        trains=trains
    )

@app.route('/localPaymentGateway', methods=['GET'])
def localPaymentGateway():

    train_no = request.args.get('train_no')

    db = get_db()
    cursor = db.cursor()

    cursor.execute("""

        SELECT
            TrainNumber,
            name,
            from1,
            to1,
            local_fare,
            train_type

        FROM trains

        WHERE TrainNumber = %s

    """, (train_no,))

    train = cursor.fetchone()

    cursor.close()
    db.close()

    if not train:
        return "Train not found"

    return render_template(

        'localPaymentGateway.html',

        train_no=train['TrainNumber'],
        train_name=train['name'],
        from1=train['from1'],
        to1=train['to1'],
        fare=train['local_fare'],
        train_type=train['train_type']
    )

@app.route('/generate_local_ticket', methods=['POST'])
def generate_local_ticket():

    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet

    import io
    import time

    from datetime import datetime

    db = get_db()
    cursor = db.cursor()

    train_no = request.form.get('train_no')
    train_name = request.form.get('train_name')

    from1 = request.form.get('from1')
    to1 = request.form.get('to1')

    fare = int(float(request.form.get('fare')))
    train_type = request.form.get('train_type')

    # timestamp
    booking_time = datetime.now().strftime("%d-%m-%Y %H:%M:%S")

    # PNR
    pnr_no = f"PNR{int(time.time())}"

    # insert booking
    cursor.execute("""

        INSERT INTO booking
        (
            pnr_no,
            train_no,
            train_name,

            passenger_name,
            class,

            fare,
            status,

            train_type,

            from1,
            to1

        )

        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)

    """, (

        pnr_no,
        train_no,
        train_name,

        "LOCAL PASSENGER",
        "LOCAL",

        fare,
        "CNF",

        train_type,

        from1,
        to1

    ))

    # insert payment
    cursor.execute("""

        INSERT INTO payment
        (
            pnr_no,
            amount,
            payment_status,
            train_no,
            train_name,
            payment_time
        )

        VALUES (%s,%s,%s,%s,%s,%s)

    """, (

        pnr_no,
        fare,
        "PAID",
        train_no,
        train_name,
        booking_time

    ))

    db.commit()

    # PDF generation
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(buffer)

    styles = getSampleStyleSheet()

    content = []

    content.append(Paragraph("Local Train Ticket", styles['Title']))
    content.append(Spacer(1, 10))

    content.append(Paragraph(f"PNR: {pnr_no}", styles['Normal']))
    content.append(Paragraph(f"Train: {train_no} - {train_name}", styles['Normal']))
    content.append(Paragraph(f"Route: {from1} → {to1}", styles['Normal']))
    content.append(Paragraph(f"Booking Time: {booking_time}", styles['Normal']))
    content.append(Paragraph(f"Train Type: LOCAL", styles['Normal']))
    content.append(Paragraph(f"Status: CNF", styles['Normal']))
    content.append(Spacer(1, 10))
    content.append(Paragraph(f"Fare: ₹{fare}", styles['Heading2']))
    doc.build(content)
    buffer.seek(0)
    cursor.close()
    db.close()
    return send_file(
        buffer,
        as_attachment=True,
        download_name="local_ticket.pdf",
        mimetype='application/pdf'
    )

@app.route('/trainRes', methods=['GET', 'POST'])
def trainRes():
    db = get_db()
    cursor = db.cursor()

    cursor.execute("""SELECT DISTINCT from1 FROM trains WHERE train_type = 'mail' """)
    from_options = [row['from1'] for row in cursor.fetchall()]

    cursor.execute("""SELECT DISTINCT to1 FROM trains WHERE train_type = 'mail' """)
    to_options = [row['to1'] for row in cursor.fetchall()]

    selected_day = request.form.get('date1')

    trains = []

    if request.method == 'POST':
        selected_from = request.form.get('from1')
        selected_to = request.form.get('to1')
        selected_day = request.form.get('date1')

        cursor.execute(
            "SELECT TrainNumber, name,ac1,ac2,ac3,sleeper,ac1_fare,ac2_fare,ac3_fare,sleeper_fare ,from1, to1, avl_days FROM trains WHERE to1 = %s and avl_days like %s" ,
            ( selected_to,f"%{selected_day}%")
        )
        trains = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        'trainRes.html',
        from_options=from_options,
        to_options=to_options,
        trains=trains,
        selected_day=selected_day
    )

@app.route('/seatavailability', methods=['GET','POST'])
def seatavailability():

    train_no = request.args.get('train_no')
    train_name = request.args.get('train_name')
    from1 = request.args.get('from1')
    to1 = request.args.get('to1')
    date1=request.args.get('date1')
    count=0

    db = get_db()
    cursor = db.cursor()

    query=f"SELECT ac1 from trains where TrainNumber = %s"
    cursor.execute(query, (train_no,))
    resultac1 = cursor.fetchone()

    query=f"SELECT ac2 from trains where TrainNumber = %s"
    cursor.execute(query, (train_no,))
    resultac2 = cursor.fetchone()

    query=f"SELECT ac3 from trains where TrainNumber = %s"
    cursor.execute(query, (train_no,))
    resultac3 = cursor.fetchone()

    query=f"SELECT sleeper from trains where TrainNumber = %s"
    cursor.execute(query, (train_no,))
    resultsleeper = cursor.fetchone()


    selClass = request.args.get('selClass')
    nop = request.args.get('nop')

    status = None
    available_seats = None


    if selClass and nop:

        nop = int(nop)

        

        if selClass not in ['ac1', 'ac2', 'ac3', 'sleeper']:
            return "Invalid class", 400

    
        query = f"SELECT {selClass} FROM trains WHERE TrainNumber = %s"
        cursor.execute(query, (train_no,))
        result = cursor.fetchone()

        if result:
            available_seats = result[selClass]
        else:
            available_seats = 0

        if available_seats >= nop:
            status = "CNF"
        else:
            count=count+1
            status =f"WL{count}" 


        cursor.close()
        db.close()
    print("SEAT DATE:", date1)    

    return render_template(
        'seatavailable.html',
        train_no=train_no,
        train_name=train_name,
        from1=from1,
        to1=to1,
        status=status,
        available_seats=available_seats,
        resultac1=resultac1,
        resultac2=resultac2,
        resultac3=resultac3,
        resultsleeper=resultsleeper,
        date1=date1
    )

@app.route('/passenger_page', methods=['GET'])
def passenger_page():

    train_no = request.args.get('train_no')
    selClass = request.args.get('selClass')
    nop = request.args.get('nop')
    date1 = request.args.get('date1')

    if not train_no or not selClass or not nop:
        return "Missing data", 400

    nop = int(nop)

    # safety check
    if selClass not in ['ac1', 'ac2', 'ac3', 'sleeper']:
        return "Invalid class", 400

    #db = get_db()
    #cursor = db.cursor()

    #query = f"""
        #UPDATE trains
        #SET {selected_class} = {selected_class} - %s
        #WHERE TrainNumber = %s
    #"""

    #cursor.execute(query, (nop, train_no))
    #db.commit()

    #cursor.close()
    #db.close()
    print("PASSENGER DATE:", date1)
    return render_template(
        'passenger.html',
        train_no=train_no,
        selClass=selClass,
        nop=nop,
        date1=date1
    )
    


@app.route('/calculate_price', methods=['POST'])
def calculate_price():

    train_no = request.form.get('train_no')
    selClass = request.form.get('selClass')
    date1 = request.form.get('date1')

    name = request.form.get('p1_name') 
    namesec = request.form.get('p2_name')
    namethi = request.form.get('p3_name')
    namefou = request.form.get('p4_name')

    gender = request.form.get('p1_gender')
    gendersec = request.form.get('p2_gender')
    genderthi = request.form.get('p3_gender')
    genderfou = request.form.get('p4_gender')

    db = get_db()
    cursor = db.cursor()

    if selClass == "ac1":
        fare_column = "ac1_fare"
    elif selClass == "ac2":
        fare_column = "ac2_fare"
    elif selClass == "ac3":
        fare_column = "ac3_fare"
    elif selClass == "sleeper":
        fare_column = "sleeper_fare"
    else:
        return "Invalid class"

    cursor.execute(f"""SELECT {fare_column},name,from1,to1,train_type FROM trains WHERE TrainNumber = %s""", (train_no,))

    result = cursor.fetchone()

    if not result:
        return "Train not found"
    fare = result[fare_column]
    train_name = result['name']
    from1 = result['from1']
    to1 = result['to1']
    train_type = result['train_type']
    count = 0
    for i in range(1, 5):
        name_field = request.form.get(f'p{i}_name')
        if name_field and name_field.strip():
            count += 1
        else:
            break
    total_price = fare * count
    cursor.close()
    db.close()
    return render_template(
        'calculate_price.html',
        name=name,
        namesec=namesec,
        namethi=namethi,
        namefou=namefou,
        gender=gender,
        gendersec=gendersec,
        genderthi=genderthi,
        genderfou=genderfou,
        nop=count,   
        fare=fare,
        total_price=total_price,
        train_no=train_no,
        selClass=selClass,
        date1=date1,
        train_name=train_name,
        from1=from1,
        to1=to1,
        train_type=train_type
    )


@app.route('/generate_pdf', methods=['POST'])
def generate_pdf():

    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet

    import io
    import time

    from datetime import datetime

    db = get_db()
    cursor = db.cursor()

    train_no = request.form.get('train_no')
    train_name = request.form.get('train_name')
    from1 = request.form.get('from1')
    to1 = request.form.get('to1')
    selClass = request.form.get('selClass')
    train_type = request.form.get('train_type')  # NEW
    journey_day = request.form.get('date1')

    fare = int(float(request.form.get('fare')))
    booking_time = datetime.now().strftime("%d-%m-%Y %H:%M:%S")

    passengers = [
        (request.form.get('name'), request.form.get('gender')),
        (request.form.get('namesec'), request.form.get('gendersec')),
        (request.form.get('namethi'), request.form.get('genderthi')),
        (request.form.get('namefou'), request.form.get('genderfou')),
    ]

    count = 0
    for p in passengers:
        if p[0]:
            count += 1
        else:
            break

    total_price = fare * count

    import time
    booking_group_id = f"BKG{int(time.time())}"
    pnr_no = f"PNR{int(time.time())}" #fixneeded

    available_seats = 0

    
    cursor.execute(f"""
            SELECT {selClass} FROM trains WHERE TrainNumber = %s
        """, (train_no,))
    result = cursor.fetchone()
    available_seats = result[selClass]

    cnf_count = 0

# current WL count
    cursor.execute("""SELECT COUNT(*) as total FROM booking WHERE train_no = %s AND class = %s AND journey_day = %s AND status LIKE %s""",(train_no, selClass, journey_day, "WL%",))

    wl_result = cursor.fetchone()
    wl_counter = wl_result['total']

    for pname, pgender in passengers:

        if not pname:
            break

    # LOCAL TRAIN
        if train_type == "local":

            status = "CNF"

        else:

        # CNF AVAILABLE
            if cnf_count < available_seats:

                status = "CNF"
                cnf_count += 1

        # WAITING LIST
            else:

                wl_counter += 1
                status = f"WL{wl_counter:02d}"
        # insert row
        cursor.execute("""
            INSERT INTO booking (
                pnr_no, booking_group_id,
                train_no, train_name, from1, to1,
                class, train_type,
                passenger_name, passenger_gender,
                fare, total_price, status, journey_day
            )
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            pnr_no, booking_group_id,
            train_no, train_name, from1, to1,
            selClass, train_type,
            pname, pgender,
            fare, total_price, status, journey_day
        ))
       

    cursor.execute("""
            INSERT INTO pnr_server (
                pnr_no
            )
            VALUES (%s)
        """, (
            pnr_no
        ))

    cursor.execute(f"""
        UPDATE trains
        SET {selClass} = {selClass} - %s
        WHERE TrainNumber = %s
    """, (cnf_count, train_no))

    cursor.execute("""

    INSERT INTO payment
        (
            pnr_no,
            amount,
            payment_status,
            train_no,
            train_name,
            payment_time
        )

        VALUES (%s,%s,%s,%s,%s,%s)

    """, (

        pnr_no,
        total_price,
        "PAID",
        train_no,
        train_name,
        booking_time

    ))

    db.commit()

    

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer)
    styles = getSampleStyleSheet()
    content = []

    content.append(Paragraph("Train Ticket", styles['Title']))
    content.append(Spacer(1, 10))

    content.append(Paragraph(f"PNR: {pnr_no}", styles['Normal']))
    content.append(Paragraph(f"Train: {train_no} - {train_name}", styles['Normal']))
    content.append(Paragraph(f"Route: {from1} → {to1}", styles['Normal']))
    content.append(Spacer(1, 10))

    # fetch from DB (real data)
    cursor.execute("""
        SELECT passenger_name, passenger_gender, status
        FROM booking
        WHERE booking_group_id = %s
    """, (booking_group_id,))

    rows = cursor.fetchall()

    for i, row in enumerate(rows, start=1):
        content.append(Paragraph(f"Passenger {i}", styles['Heading3']))
        content.append(Paragraph(f"Name: {row['passenger_name']}", styles['Normal']))
        content.append(Paragraph(f"Gender: {row['passenger_gender']}", styles['Normal']))
        content.append(Paragraph(f"Status: {row['status']}", styles['Normal']))
        content.append(Paragraph(f"Fare: ₹{fare}", styles['Normal']))
        content.append(Spacer(1, 10))

    content.append(Paragraph(f"Total Price: ₹{total_price}", styles['Heading2']))

    doc.build(content)
    buffer.seek(0)

    cursor.close()
    db.close()

    print("FINAL DATE:", journey_day)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="ticket.pdf",
        mimetype='application/pdf'
    )



@app.route('/success')
def success():

    return render_template('local_success.html')

@app.route('/cancellation', methods=['GET', 'POST'])
def cancellation():
    db = get_db()
    cursor = db.cursor()

    cursor.execute("SELECT DISTINCT pnr_no FROM booking")
    pnr_no = [row['pnr_no'] for row in cursor.fetchall()]

    msg = ""

    booking = []

    if request.method == 'POST':
        
            selected_pnr = request.form.get('pnr')

            cursor.execute(
            "SELECT id,passenger_name FROM booking WHERE pnr_no = %s",
            ( selected_pnr,)
        )
            booking = cursor.fetchall()
    
        
            selected_ids = request.form.getlist('selected_id')

            for selected_id in selected_ids:

    # get passenger details first
                cursor.execute("""SELECT pnr_no,train_no, class, status, train_type, journey_day FROM booking WHERE id = %s """, (selected_id,))

                passenger = cursor.fetchone()

                if passenger:

                    train_no = passenger['train_no']
                    selClass = passenger['class']
                    status = passenger['status']
                    train_type = passenger['train_type']
                    journey_day = passenger['journey_day']
                    pnr_no = passenger['pnr_no']

                    cursor.execute(""" UPDATE payment SET payment_status = 'REFUNDED' WHERE pnr_no = %s """, (pnr_no,))

        # only CNF affects seats
                    if status == "CNF" and train_type != "local":

                    # delete passenger FIRST
                        cursor.execute("""
                        DELETE FROM booking WHERE id = %s """, (selected_id,))

                    # restore one seat
                        cursor.execute(f"""
                        UPDATE trains SET {selClass} = {selClass} + 1 WHERE TrainNumber = %s """, (train_no,))

                    # find WL01
                        cursor.execute(""" SELECT id, status FROM booking WHERE train_no = %s AND class = %s AND journey_day = %s AND status LIKE %s ORDER BY status ASC LIMIT 1
                        """, (train_no, selClass, journey_day, "WL%"))

                        wl_passenger = cursor.fetchone()

                        # promote WL01
                        if wl_passenger:

                           wl_id = wl_passenger['id']

                           cursor.execute(""" UPDATE booking SET status = 'CNF' WHERE id = %s """, (wl_id,))
                           cursor.execute(f"""UPDATE trains SET {selClass} = {selClass} - 1 WHERE TrainNumber = %s """, (train_no,))
                          #  NOW fetch remaining WL rows
                        cursor.execute(""" SELECT id, status FROM booking WHERE train_no = %s
                        AND class = %s AND journey_day = %s AND status LIKE %s
                        ORDER BY status ASC """, (train_no, selClass, journey_day, "WL%"))

                        remaining_wl = cursor.fetchall()

                        counter = 1

                        for wl in remaining_wl:

                            new_status = f"WL{counter:02d}"

                            cursor.execute("""UPDATE booking SET status = %s WHERE id = %s """, (new_status, wl['id']))

                            counter += 1

#  WL passenger cancellation
                    else:

    # delete WL passenger
                        cursor.execute("""
                        DELETE FROM booking
                        WHERE id = %s """, (selected_id,))

    #  re-number remaining WL queue
                        cursor.execute(""" SELECT id, status FROM booking WHERE train_no = %s
                        AND class = %s AND journey_day = %s AND status LIKE %s
                        ORDER BY status ASC """, (train_no, selClass, journey_day, "WL%"))

                        remaining_wl = cursor.fetchall()

                        counter = 1

                        for wl in remaining_wl:

                            new_status = f"WL{counter:02d}"

                            cursor.execute(""" UPDATE booking SET status = %s 
                                           WHERE id = %s""", (new_status, wl['id']))

                            counter += 1
            if selected_ids:
                msg = "Cancellation completed successfully"
    db.commit()
        

    cursor.close()
    db.close()

    return render_template(
        'cancellation.html',
        pnr_no=pnr_no,
        booking=booking,
        msg=msg
    )

@app.route('/payment', methods=['GET', 'POST'])
def payment():

    return render_template(

        'paymentgateway.html',

        name=request.form.get('name'),
        namesec=request.form.get('namesec'),
        namethi=request.form.get('namethi'),
        namefou=request.form.get('namefou'),

        gender=request.form.get('gender'),
        gendersec=request.form.get('gendersec'),
        genderthi=request.form.get('genderthi'),
        genderfou=request.form.get('genderfou'),

        train_name=request.form.get('train_name'),
        from1=request.form.get('from1'),
        to1=request.form.get('to1'),

        fare=request.form.get('fare'),
        total_price=request.form.get('total_price'),
        nop=request.form.get('nop'),

        train_no=request.form.get('train_no'),
        selClass=request.form.get('selClass'),
        train_type=request.form.get('train_type'),

        date1=request.form.get('date1')
    )
@app.route('/help')
def help():

    if 'loggedin' not in session:
        return redirect(url_for('login'))

    return render_template('help2.html')

if __name__ == '__main__':
    app.run(debug=True)
