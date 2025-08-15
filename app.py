# set-Executionpolicy -scope process -Executionpolicy Bypass  
# env\Scripts\activate
import random
from flask import Flask, render_template, url_for, request, session, redirect, jsonify, send_file, g, Response

from datetime import datetime
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, IntegerField, SubmitField, DateField, IntegerField, SelectField, DateTimeField
from wtforms.validators import input_required, length, ValidationError, DataRequired, Optional
from flask_wtf.file import FileField, FileRequired, FileAllowed
from flask_bcrypt import Bcrypt
import psycopg2
import base64
import os
from random import choice
from string import ascii_letters
from camera import VideoCamera, communication
import time
from flask import jsonify

#----------------------------------------INIT AREA------------------------------------------
serverIP = "172.20.10.3"
#serverIP = "127.0.0.1"


#flask init
app = Flask(__name__)
app.config['SECRET_KEY'] = '12345678'
camera = VideoCamera(serverIP)
communication = communication(serverIP)

#SQL init

def get_db():
    if 'db' not in g:
        g.db = psycopg2.connect(
            dbname="project1",
            user="postgres",
            password="4llllk232323",
            host="localhost"
        )
    return g.db

@app.teardown_appcontext
def close_db_connection(error):
    db = g.pop('db', None)
    if db is not None:
        db.close()


bcrypt = Bcrypt(app)

#----------------------------globle variable and funtion------------------------------------------------

class UploadForm(FlaskForm):
    id = StringField(validators = [input_required(), length(min=8, max=36)], render_kw={"placeholder":"mã số sinh viên"})
    image = FileField('Chọn ảnh', validators=[
        FileRequired(),
        FileAllowed(['jpg', 'jpeg', 'png', 'bmp', 'gif'], 'Chỉ chấp nhận ảnh!')
    ])
    submit = SubmitField('Gửi ảnh')
    def validate_id(self, id):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM students WHERE student_id= %s)", (id.data,))
        exitting_id = cur.fetchone()[0]
        cur.close()
        if not exitting_id:
            raise ValidationError("Student code does not exit")

# form tạo tài khoản, chỉ người quản lý được dùng
class Create_Accout_form(FlaskForm):
    name = StringField(validators = [input_required(), length(min=4, max=36)], render_kw={"placeholder":"account name"})
    password = PasswordField(validators = [input_required(), length(min=4, max=36)], render_kw={"placeholder":"Password"})
    retypePassword = PasswordField(validators = [input_required(), length(min=4, max=36)], render_kw={"placeholder":"Retype Password"})
    type = SelectField('loại tài khoản', choices=[('Teacher',"giáo viên"),('Student','sinh viên'),('Admin','quản lý')] )
    personId = StringField(validators = [Optional(), length(min=8, max=36)], render_kw={"placeholder":" mã định danh"})
    submit = SubmitField("create")
    def validate_personId(self,personId):
        if not type == "Admin" and not personId: 
            raise ValidationError("Non admin accout neeed an identification id")
        if self.type == "Student":
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT EXISTS(SELECT 1 FROM students WHERE student_id = %s)", (personId.data,))
            exitting_student = cur.fetchone()[0]
            cur.close()
            if not exitting_student:
                raise ValidationError("Student Id not exit")
        elif self.type == "Teacher":
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT EXISTS(SELECT 1 FROM teachers WHERE teacher_id = %s)", (personId.data,))
            exitting_teacher = cur.fetchone()[0]
            cur.close()
            if not exitting_teacher:
                raise ValidationError("Teacher Id not exit")
            
    def validate_password(self, password):
        if password.data != self.retypePassword.data:
            raise ValidationError("Password does not match, please re-enter")
    def validate_name(self, name):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM accounts WHERE account_name = %s)", (name.data,))
        exitting_name = cur.fetchone()[0]
        cur.close()
        if exitting_name:
            raise ValidationError("The account name already exists, please choose another name")
        
# tạo giáo viên, chỉ người quản lý được dùng:
class create_teacher_form(FlaskForm):
    id = StringField(validators = [input_required(), length(min=8, max=36)], render_kw={"placeholder":"mã giáo viên"})
    name = StringField(validators = [input_required(), length(min=1, max=128)], render_kw={"placeholder":"tên giáo viên"})
    submit = SubmitField("create")
    def validate_id(self, id):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM teachers WHERE teacher_id= %s)", (id.data,))
        exitting_id = cur.fetchone()[0]
        cur.close()
        if exitting_id:
            raise ValidationError("Teacher code already exists")
        

class update_teacher_form(FlaskForm):
    id = StringField(render_kw={"placeholder":"mã giáo viên"})
    name = StringField(validators = [input_required(), length(min=1, max=128)], render_kw={"placeholder":"tên giáo viên"})
    submit = SubmitField("update")

        
# tạo subject, chỉ người quản lý được dùng:
class create_subject_form(FlaskForm):
    id = StringField(validators = [input_required(), length(min=8, max=36)], render_kw={"placeholder":"mã môn học"})
    name = StringField(validators = [input_required(), length(min=1, max=128)], render_kw={"placeholder":"tên môn học"})
    submit = SubmitField("create")
    def validate_id(self, id):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM subjects WHERE subject_id= %s)", (id.data,))
        exitting_id = cur.fetchone()[0]
        cur.close()
        if exitting_id:
            raise ValidationError("subject id already exists")
        
class update_subject_form(FlaskForm):
    id = StringField(render_kw={"placeholder":"mã môn học"})
    name = StringField(validators = [input_required(), length(min=1, max=128)], render_kw={"placeholder":"tên môn học"})
    submit = SubmitField("update")

        
# tạo địa điểm:
class create_location_form(FlaskForm):
    id = StringField(validators = [input_required(), length(min=1, max=16)], render_kw={"placeholder":"id địa điểm"})
    name = StringField(validators = [input_required(), length(min=1, max=128)], render_kw={"placeholder":"tên địa điểm"})
    submit = SubmitField("create")
    def validate_id(self, id):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM locations WHERE location_id= %s)", (id.data,))
        exitting_name = cur.fetchone()[0]
        cur.close()
        if exitting_name:
            raise ValidationError("location id already exists")
        
class update_location_form(FlaskForm):
    id = StringField(validators = [input_required(), length(min=1, max=16)], render_kw={"placeholder":"id địa điểm"})
    name = StringField(validators = [input_required(), length(min=1, max=128)], render_kw={"placeholder":"tên địa điểm"})
    submit = SubmitField("update")
        
# tạo class
class create_class_form(FlaskForm):
    id = StringField(validators = [input_required(), length(min=1, max=16)], render_kw={"placeholder":"id lớp"})
    name = StringField(validators = [input_required(), length(min=1, max=128)], render_kw={"placeholder":"tên lớp học"})
    teacher = StringField(validators = [input_required(), length(min=10, max=16)], render_kw={"placeholder":"id giáo viên"})
    submit = SubmitField("create")
    def validate_id(self, id):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM classes WHERE class_id= %s)", (id.data,))
        exitting_name = cur.fetchone()[0]
        cur.close()
        if exitting_name:
            raise ValidationError("class id already exists")
    def validate_teacher(self, teacher):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM teachers WHERE teacher_id= %s)", (teacher.data,))
        exitting_teacher = cur.fetchone()[0]
        cur.close()
        if not exitting_teacher:
            raise ValidationError("teacher id is not exists")
        
class update_class_form(FlaskForm):
    id = StringField(render_kw={"placeholder":"id lớp"})
    name = StringField(validators = [input_required(), length(min=1, max=128)], render_kw={"placeholder":"tên lớp học"})
    teacher = StringField(validators = [input_required(), length(min=10, max=16)], render_kw={"placeholder":"id giáo viên"})
    submit = SubmitField("update")
    def validate_teacher(self, teacher):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM teachers WHERE teacher_id= %s)", (teacher.data,))
        exitting_teacher = cur.fetchone()[0]
        cur.close()
        if not exitting_teacher:
            raise ValidationError("teacher id is not exists")
        
# tạo lesson group
class create_lesson_groups_form(FlaskForm):
    id = StringField(validators = [input_required(), length(min=1, max=36)], render_kw={"placeholder":"id nhóm buổi học"})
    name = StringField(validators = [input_required(), length(min=1, max=128)], render_kw={"placeholder":"tên buổi học"})
    subject = StringField(validators = [input_required(), length(min=1, max=36)], render_kw={"placeholder":"id môn học"})
    submit = SubmitField("create")
    def validate_id(self, id):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM lesson_groups WHERE group_id= %s)", (id.data,))
        exitting_name = cur.fetchone()[0]
        cur.close()
        if exitting_name:
            raise ValidationError("lesson group id already exists")
    def validate_subject(self, subject):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM subjects WHERE subject_id= %s)", (subject.data,))
        exitting_subject = cur.fetchone()[0]
        cur.close()
        if not exitting_subject:
            raise ValidationError("subjet id is not exists")
        


class update_lesson_groups_form(FlaskForm):
    id = StringField(validators = [input_required(), length(min=1, max=36)], render_kw={"placeholder":"id nhóm buổi học"})
    name = StringField(validators = [input_required(), length(min=1, max=128)], render_kw={"placeholder":"tên buổi học"})
    subject = StringField(validators = [input_required(), length(min=1, max=36)], render_kw={"placeholder":"id môn học"})
    submit = SubmitField("update")
    def validate_subject(self, subject):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM subjects WHERE subject_id= %s)", (subject.data,))
        exitting_subject = cur.fetchone()[0]
        cur.close()
        if not exitting_subject:
            raise ValidationError("subjet id is not exists")


# form tạo sinh viên, chỉ khả dụng cho người quản lý:
class create_student_Data_form(FlaskForm):
    id = StringField(validators = [input_required(), length(min=8, max=36)], render_kw={"placeholder":"mã số sinh viên"})
    name = StringField(validators = [input_required(), length(min=1, max=128)], render_kw={"placeholder":"tên sinh viên"})
    birthday = DateField(validators = [DataRequired()], format='%Y-%m-%d', render_kw={"placeholder":"ngày tháng năm sinh"})
    Class = StringField(validators = [input_required(), length(min=1, max=36)], render_kw={"placeholder":"mã lớp"})
    submit = SubmitField("create")
    def validate_id(self, id):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM students WHERE student_id= %s)", (id.data,))
        exitting_id = cur.fetchone()[0]
        cur.close()
        if exitting_id:
            raise ValidationError("Student code already exists")
    def validate_Class(self,Class):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM classes WHERE class_id= %s)", (Class.data,))
        exitting_class = cur.fetchone()[0]
        cur.close()
        if not exitting_class:
            raise ValidationError("class id is not exists")

class update_student_Data_form(FlaskForm):
    id = StringField(render_kw={"placeholder":"mã số sinh viên"})
    name = StringField(validators = [input_required(), length(min=1, max=128)], render_kw={"placeholder":"tên sinh viên"})
    birthday = DateField(validators = [DataRequired()], format='%Y-%m-%d', render_kw={"placeholder":"ngày tháng năm sinh"})
    Class = StringField(validators = [input_required(), length(min=1, max=36)], render_kw={"placeholder":"mã lớp"})
    submit = SubmitField("update")
    def validate_Class(self,Class):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM classes WHERE class_id= %s)", (Class.data,))
        exitting_class = cur.fetchone()[0]
        cur.close()
        if not exitting_class:
            raise ValidationError("class id is not exists")

# tạo thiết bị, không nên dùng trong thực tế:
class create_device_form(FlaskForm):
    token = StringField(validators = [input_required(), length(min=1, max=36)], render_kw={"placeholder":"token thiết bị"})
    type = StringField(validators = [input_required(), length(min=1, max=3)], render_kw={"placeholder":"loại thiết bị"})
    version = StringField(validators = [input_required(), length(min=1, max=24)], render_kw={"placeholder":"phiên bản phần mềm"})
    author = StringField(validators = [input_required(), length(min=1, max=36)], render_kw={"placeholder":"id giáo viên sử dụng"})
    location = StringField(validators = [input_required(), length(min=1, max=36)], render_kw={"placeholder":"id vị trí sử dụng"})
    submit = SubmitField("create")
    def validate_token(self, token):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM devices WHERE device_token= %s)", (token.data,))
        exitting_token = cur.fetchone()[0]
        cur.close()
        if exitting_token:
            raise ValidationError("token id already exists")
    def validate_author(self, author):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM teachers WHERE teacher_id= %s)", (author.data,))
        exitting_author = cur.fetchone()[0]
        cur.close()
        if not exitting_author:
            raise ValidationError("teacher id is not exists")
    def validate_location(self, location):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM locations WHERE location_id= %s)", (location.data,))
        exitting_location = cur.fetchone()[0]
        cur.close()
        if not exitting_location:
            raise ValidationError("location id is not exists")
        

class update_device_form(FlaskForm):
    token = StringField(render_kw={"placeholder":"token thiết bị"})
    type = StringField(validators = [input_required(), length(min=1, max=3)], render_kw={"placeholder":"loại thiết bị"})
    version = StringField(validators = [input_required(), length(min=1, max=24)], render_kw={"placeholder":"phiên bản phần mềm"})
    author = StringField(validators = [input_required(), length(min=1, max=36)], render_kw={"placeholder":"id giáo viên sử dụng"})
    location = StringField(validators = [input_required(), length(min=1, max=36)], render_kw={"placeholder":"id vị trí sử dụng"})
    submit = SubmitField("update")
    def validate_author(self, author):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM teachers WHERE teacher_id= %s)", (author.data,))
        exitting_author = cur.fetchone()[0]
        cur.close()
        if not exitting_author:
            raise ValidationError("teacher id is not exists")
    def validate_location(self, location):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM locations WHERE location_id= %s)", (location.data,))
        exitting_location = cur.fetchone()[0]
        cur.close()
        if not exitting_location:
            raise ValidationError("location id is not exists")

# tạo buổi học:
class create_lesson_form(FlaskForm):
    id = StringField(validators = [input_required(), length(min=1, max=36)], render_kw={"placeholder":"id buổi học"})
    name = StringField(validators = [input_required(), length(min=1, max=128)], render_kw={"placeholder":"tên buổi học"})
    start = DateTimeField('Thời gian bắt đầu',format='%Y-%m-%d %H:%M:%S',validators=[DataRequired()])
    end = DateTimeField('Thời gian kết thúc',format='%Y-%m-%d %H:%M:%S',validators=[DataRequired()])
    group = StringField(validators = [input_required(), length(min=1, max=36)], render_kw={"placeholder":"id nhóm buổi học"})
    teacher = StringField(validators = [input_required(), length(min=10, max=16)], render_kw={"placeholder":"id giáo viên"})
    location = StringField(validators = [input_required(), length(min=1, max=36)], render_kw={"placeholder":"id vị trí sử dụng"})
    submit = SubmitField("create")
    def validate_group(self, group):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM lesson_groups WHERE group_id= %s)", (group.data,))
        exitting_group = cur.fetchone()[0]
        cur.close()
        if not exitting_group:
            raise ValidationError("lesson group id is not exists")
    def validate_teacher(self, teacher):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM teachers WHERE teacher_id= %s)", (teacher.data,))
        exitting_teacher = cur.fetchone()[0]
        cur.close()
        if not exitting_teacher:
            raise ValidationError("teacher id is not exists")
    def validate_location(self, location):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM locations WHERE location_id= %s)", (location.data,))
        exitting_location = cur.fetchone()[0]
        cur.close()
        if not exitting_location:
            raise ValidationError("location id is not exists")
        

class update_lesson_form(FlaskForm):
    id = StringField(render_kw={"placeholder":"id buổi học"})
    name = StringField(validators = [input_required(), length(min=1, max=128)], render_kw={"placeholder":"tên buổi học"})
    start = DateTimeField('Thời gian bắt đầu',format='%Y-%m-%d %H:%M:%S',validators=[DataRequired()])
    end = DateTimeField('Thời gian kết thúc',format='%Y-%m-%d %H:%M:%S',validators=[DataRequired()])
    group = StringField(validators = [input_required(), length(min=1, max=36)], render_kw={"placeholder":"id nhóm buổi học"})
    teacher = StringField(validators = [input_required(), length(min=1, max=16)], render_kw={"placeholder":"id giáo viên"})
    location = StringField(validators = [input_required(), length(min=1, max=36)], render_kw={"placeholder":"id vị trí sử dụng"})
    submit = SubmitField("update")
    def validate_group(self, group):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM lesson_groups WHERE group_id= %s)", (group.data,))
        exitting_group = cur.fetchone()[0]
        cur.close()
        if not exitting_group:
            raise ValidationError("lesson group id is not exists")
    def validate_teacher(self, teacher):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM teachers WHERE teacher_id= %s)", (teacher.data,))
        exitting_teacher = cur.fetchone()[0]
        cur.close()
        if not exitting_teacher:
            raise ValidationError("teacher id is not exists")
    def validate_location(self, location):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT EXISTS(SELECT 1 FROM locations WHERE location_id= %s)", (location.data,))
        exitting_location = cur.fetchone()[0]
        cur.close()
        if not exitting_location:
            raise ValidationError("location id is not exists")

# from đăng nhập
class login_form(FlaskForm):
    name = StringField(validators = [input_required(), length(min=4, max=36)], render_kw={"placeholder":"Accout"})
    password = PasswordField(validators = [input_required(), length(min=4, max=36)], render_kw={"placeholder":"password"})
    submit = SubmitField("log in")


            
class sessionHandleSimple():
    def login(self,id,name,type,personId = "None"):
        session["accId"] = id
        session["name"] = name
        session["type"] = type
        session["isLogin"] = True
        if type == "Student":
            session["studentId"] = personId
        elif type == "Teacher":
            session["teacherId"] = personId
        

    def logout(self):
        session.pop('accId', None)
        session.pop('name', None)
        session.pop('type', None)
        session.pop('isLogin', None)
        session.pop('studentId', None)
        session.pop('teacherId', None)
    
    def getName(self):
        if "name" in session and session["name"]:
            return session["name"]
        return "None"
    
    def getType(self):
        if "type" in session and session["type"]:
            return session["type"]
        return "None"
    
    def getPersonId(self):
        if session["type"] == "Student":
            return session.get("studentId")
        elif session["type"] == "Teacher":
            return session.get("teacherId")
        return None

    def isLogOn(self):
        if "isLogin" not in session or not session["isLogin"]:
            return False
        return True
    
    def isAdmin(self):
        return  session["type"] == "Admin"

SH = sessionHandleSimple()


#-------------------------------------------ACTUAL ROUTE AREA-------------------------------------------       


@app.route('/', methods = ['POST','GET'])
def index():
    return render_template('mainPage.html', SH = SH)

#=====================login, logout, register======================
@app.route('/login', methods = ['POST','GET'])
def login():
    form = login_form()
    if form.validate_on_submit():
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT account_id, account_name, account_password, account_isAdmin, student_id, teacher_id FROM accounts WHERE account_name = %s", (form.name.data,))
        data = cur.fetchone()
        if not data:
            return redirect('/')
        acc = data
        cur.close()
        if acc:
            accId = acc[0]
            accName = acc[1]
            accPass = acc[2]
            accIsAdmin = acc[3]
            accStudent = acc[4]
            accTeacher = acc[5]
            if bcrypt.check_password_hash(accPass, form.password.data):
                if accIsAdmin:
                    accType = 'Admin'
                    SH.login(accId,accName,accType)
                elif accStudent:
                    accType = "Student"
                    SH.login(accId,accName,accType,accStudent)
                else:
                    accType = 'Teacher'
                    SH.login(accId,accName,accType,accTeacher)
                return redirect('/')
    return render_template('login.html', form = form, SH = SH)


@app.route('/register', methods = ['POST','GET'])
def register():
#    if not SH.isLogOn() or not SH.isAdmin:
#        return redirect('/login')
    form = Create_Accout_form()
    if form.validate_on_submit():
        accName = form.name.data
        accPass = form.password.data
        accType = form.type.data
        accPerson = form.personId.data
        encrypassword = bcrypt.generate_password_hash(accPass).decode('utf-8')
        conn = get_db()
        cur = conn.cursor()
        if accType == "Admin":
            cur.execute(
                "INSERT INTO accounts (account_name, account_password, account_isAdmin) VALUES (%s, %s, %s)",
                (accName, encrypassword, True)
            )
            conn.commit()
        elif accType == "Student":
            cur.execute(
                "INSERT INTO accounts (account_name, account_password, student_id) VALUES (%s, %s, %s)",
                (accName, encrypassword, accPerson)
            )
            conn.commit()
        elif accType == "Teacher":
            cur.execute(
                "INSERT INTO accounts (account_name, account_password, teacher_id) VALUES (%s, %s, %s)",
                (accName, encrypassword, accPerson)
            )
            conn.commit()
        cur.close()
        return redirect('/login')
    return render_template('new_accout.html', form = form, SH = SH)


@app.route('/logout')
def logout():
    SH.logout()
    return redirect('/')

#==========================create thing====================

#cần bổ sung, thay đổi:
# teacher: done
# Subjects: done
# Class: done
# location:  done
# LessonGroup:  done
# student: done
# device: done
# Lesson: done
#==============

@app.route('/CreateNewTeacher',methods = ['POST','GET'])
def CreateNewTeacher():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    form = create_teacher_form()
    if form.validate_on_submit():
        id = form.id.data 
        name = form.name.data
        conn = get_db()
        cur = conn.cursor()

        cur.execute(
            "INSERT INTO teachers (teacher_id, teacher_name) VALUES (%s, %s)",
            (id, name)
        )
        conn.commit()

        cur.close()
        return redirect('/TeacherPage')
    return render_template('CreateNewTeacher.html', form = form, SH = SH)


@app.route('/CreateNewSubject',methods = ['POST','GET'])
def CreateNewSubject():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    form = create_subject_form()
    if form.validate_on_submit():
        id = form.id.data 
        name = form.name.data
        conn = get_db()
        cur = conn.cursor()

        cur.execute(
            "INSERT INTO subjects (subject_id, subject_name) VALUES (%s, %s)",
            (id, name)
        )
        conn.commit()

        cur.close()
        return redirect('/SubjectPage')
    return render_template('CreateNewSubjects.html', form = form, SH = SH)

@app.route('/CreateNewLocation',methods = ['POST','GET'])
def CreateNewLocation():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    form = create_location_form()
    if form.validate_on_submit():
        id = form.id.data 
        name = form.name.data
        conn = get_db()
        cur = conn.cursor()

        cur.execute(
            "INSERT INTO locations (location_id, location_name) VALUES (%s, %s)",
            (id, name)
        )

        conn.commit()
        cur.close()
        return redirect('/LocationPage')
    return render_template('CreateNewLocation.html', form = form, SH = SH)

#tạo class mới
@app.route('/CreateNewClass',methods = ['POST','GET'])
def CreateNewClass():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    form = create_class_form()
    if form.validate_on_submit():
        id = form.id.data 
        name = form.name.data
        teacherId = form.teacher.data
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO accounts (class_id, class_name, class_teacher) VALUES (%s, %s, %s)",
            (id, name, teacherId)
        )
        conn.commit()
        cur.close()
        return redirect('/ClassPage')
    return render_template('CreateNewClass.html', form = form, SH = SH)


@app.route('/CreateNewLessonGroup',methods = ['POST','GET'])
def CreateNewLessonGroup():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    form = create_lesson_groups_form()
    if form.validate_on_submit():
        id = form.id.data 
        name = form.name.data
        subject = form.subject.data
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO lesson_groups (group_id, group_name, group_subject) VALUES (%s, %s, %s)",
            (id, name, subject)
        )
        conn.commit()
        cur.close()
        return redirect('/LessonGroupPage')
    return render_template('CreateNewLessonGroup.html', form = form, SH = SH)


@app.route('/CreateNewStudent',methods = ['POST','GET'])
def CreateNewStudent():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    form = create_student_Data_form()
    if form.validate_on_submit():
        id = form.id.data 
        name = form.name.data
        birthday = form.birthday.data
        studentClass = form.Class.data
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO students (student_id, student_name, student_birthday, student_class) VALUES (%s, %s, %s, %s)",
            (id, name, birthday, studentClass)
        )
        conn.commit()
        cur.close()
        return redirect('/StudentPage')
    return render_template('CreateNewStudent.html', form = form, SH = SH)


@app.route('/CreateNewDevice',methods = ['POST','GET'])
def CreateNewDevice():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    form = create_device_form()
    if form.validate_on_submit():
        token = form.token.data 
        type = form.type.data
        version = form.version.data
        author = form.author.data
        location = form.location.data
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO devices (device_token, device_type, device_version, device_author, device_location) VALUES (%s, %s, %s, %s, %s)",
            (token, type, version, author, location)
        )
        conn.commit()
        cur.close()
        communication.sendCommand("","","updateDeviceList:")
        return redirect('/DevicePage')
    return render_template('CreateNewDevice.html', form = form, SH = SH)


@app.route('/CreateNewLesson',methods = ['POST','GET'])
def CreateNewLesson():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    form = create_lesson_form()
    if form.validate_on_submit():
        id = form.id.data
        name = form.name.data
        start = form.start.data
        end = form.start.data
        group = form.group.data
        teacher = form.teacher.data
        location = form.location.data
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO lessons (lesson_id, lesson_name, lesson_start, lesson_end, lesson_group, lesson_teacher, lesson_location) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (id, name, start, end, group, teacher, location)
        )
        conn.commit()
        cur.close()
        return redirect('/LessonPage')
    return render_template('CreateNewLesson.html', form = form, SH = SH)


#================================view page======================================
#todo:
# TeacherPage: done
# SubjectPage: done
# LocationPage: done
# ClassPage: done
# LessonGroupPage: done
# SudentPage: done
# DevicePage: done
# LessonPage: done
# AccountPage: done
# HistoryPage: done

@app.route('/TeacherPage',methods = ['POST','GET'])
def TeacherPage():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM teachers")
    rows = cur.fetchall()
    cur.close()
    return render_template('TeacherPage.html', teachers = rows, SH = SH)

@app.route('/SubjectPage',methods = ['POST','GET'])
def SubjectPage():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM subjects")
    rows = cur.fetchall()
    cur.close()
    return render_template('SubjectPage.html', Subjects = rows, SH = SH)

@app.route('/LocationPage',methods = ['POST','GET'])
def LocationPage():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM locations")
    rows = cur.fetchall()
    cur.close()
    return render_template('LocationPage.html', Locations = rows, SH = SH)

@app.route('/ClassPage',methods = ['POST','GET'])
def ClassPage():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
                SELECT classes.*, teachers.teacher_id, teachers.teacher_name
                FROM classes
                JOIN teachers ON classes.class_teacher = teachers.teacher_id
                """)
    rows = cur.fetchall()
    cur.close()
    return render_template('ClassPage.html', classes = rows, SH = SH)

@app.route('/LessonGroupPage',methods = ['POST','GET'])
def LessonGroupPage():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM lesson_groups")
    rows = cur.fetchall()
    cur.close()
    return render_template('LessonGroupPage.html', LessonGroups = rows, SH = SH)

@app.route('/StudentPage',methods = ['POST','GET'])
def SudentPage():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM students")
    rows = cur.fetchall()
    cur.close()
    return render_template('SudentPage.html', Sudents = rows, SH = SH)

@app.route('/DevicePage',methods = ['POST','GET'])
def DevicePage():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM devices")
    rows = cur.fetchall()
    cur.close()
    return render_template('DevicePage.html', Devices = rows, SH = SH)

@app.route('/LessonPage',methods = ['POST','GET'])
def LessonPage():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM lessons")
    rows = cur.fetchall()
    cur.close()
    return render_template('LessonPage.html', Lessons = rows, SH = SH)

@app.route('/AccountPage',methods = ['POST','GET'])
def AccountPage():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM accounts")
    rows = cur.fetchall()
    cur.close()
    return render_template('AccountPage.html', Accounts = rows, SH = SH)

@app.route('/HistoryPage',methods = ['POST','GET'])
def HistoryPage():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM rollcall")
    rows = cur.fetchall()
    cur.close()
    return render_template('HistoryPage.html', Historys = rows, SH = SH)


#=======================================delete thing=====================================

@app.route('/DeleteThing/<string:what>/<string:id>')
def deleteThing(id,what):
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    acceptList = {
        "teachers":"teacher_id", 
        "subjects":"subject_id",
        "locations":"location_id",
        "classes":"class_id",
        "lesson_groups":"group_id",
        "students":"student_id",
        "devices":"device_token",
        "lessons":"lesson_id"
    }
    backList = {
        "teachers":"TeacherPage", 
        "subjects":"SubjectPage",
        "locations":"LocationPage",
        "classes":"ClassPage",
        "lesson_groups":"LessonGroupPage",
        "students":"SudentPage",
        "devices":"DevicePage",
        "lessons":"LessonPage"
    }
    conn = get_db()
    cur = conn.cursor()
    if what in acceptList:
        cur.execute("DELETE FROM %s WHERE %s = %s", (what,acceptList[what],id))
        conn.commit()
    cur.close()
    return redirect(f'/{backList[what]}')


@app.route('/deleteAccout/<int:id>')
def deleteAccout(id):
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM accounts WHERE account_id = %s", (id,))
    conn.commit()
    cur.close()
    return redirect(f'/AccountPage')

@app.route('/deleteHistory/<int:id>')
def deleteHistory(id):
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM rollcall WHERE rollcall_id = %s", (id,))
    conn.commit()
    cur.close()
    return redirect(f'/HistoryPage')

#======================================update thing ==================================

# teachers: done
# subjects: done
# locations: done
# classes: done
# lesson_groups: done
# students: done
# devices: done
# lessons: done

@app.route('/UpdateThing/<string:what>/<string:id>',methods = ['POST','GET'])
def updateThing(id,what):
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    acceptList = [
        "teachers", 
        "subjects",
        "locations",
        "classes",
        "lesson_groups",
        "students",
        "devices",
        "lessons"
    ]
    if not what in acceptList:
        return 
    if what == "teachers":
        form = update_teacher_form()
        conn = get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM teachers WHERE teacher_id = %s', (id,))
        result = cur.fetchall()
        cur.close()
        if not result: 
            return redirect('/TeacherPage')
        oldData = result[0]
        if form.validate_on_submit():
            name = form.name.data
            conn = get_db()
            cur = conn.cursor()
            cur.execute("""
                UPDATE teachers
                SET teacher_name = %s
                WHERE teacher_id = %s
            """, (name, id))
            conn.commit()
            cur.close()
            return redirect('/TeacherPage')
        return render_template('UpdateTeacher.html', form = form, SH = SH, oldData = oldData)
    elif what == "subjects":
        form = update_subject_form()
        conn = get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM subjects WHERE subject_id = %s', (id,))
        result = cur.fetchall()
        cur.close()
        if not result:
            return redirect('/SubjectPage')
        oldData = result[0]
        if form.validate_on_submit():
            name = form.name.data
            conn = get_db()
            cur = conn.cursor()
            cur.execute("""
                UPDATE subjects
                SET subject_name = %s
                WHERE subject_id = %s
            """, (name, id))
            conn.commit()
            cur.close()
            return redirect('/SubjectPage')
        return render_template('UpdateSubjects.html', form = form, SH = SH, oldData = oldData)
    elif what == "locations":
        form = update_location_form()
        conn = get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM locations WHERE location_id = %s', (id,))
        result = cur.fetchall()
        cur.close()
        if not result:
            return redirect('/LocationPage')
        oldData = result[0]
        if form.validate_on_submit():
            name = form.name.data
            conn = get_db()
            cur = conn.cursor()
            cur.execute("""
                UPDATE locations
                SET location_name = %s
                WHERE location_id = %s
            """, (name, id))
            conn.commit()
            cur.close()
            return redirect('/LocationPage')
        return render_template('UpdateLocation.html', form = form, SH = SH, oldData = oldData)
    elif what == "classes":
        form = update_class_form()
        conn = get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM classes WHERE class_id = %s', (id,))
        result = cur.fetchall()
        cur.close()
        if not result:
            return redirect('/ClassPage')
        oldData = result[0]
        if form.validate_on_submit():
            name = form.name.data
            teacherId = form.teacher.data
            conn = get_db()
            cur = conn.cursor()
            cur.execute("""
                UPDATE classes
                SET class_name = %s, class_teacher = %s
                WHERE class_id = %s
            """, (name, teacherId, id))
            conn.commit()
            cur.close()
            return redirect('/ClassPage')
        return render_template('UpdateClass.html', form = form, SH = SH, oldData = oldData)
    elif what == "lesson_groups":
        form = update_lesson_groups_form()
        conn = get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM lesson_groups WHERE group_id = %s', (id,))
        result = cur.fetchall()
        cur.close()
        if not result:
            return redirect('/LessonGroupPage')
        oldData = result[0]
        if form.validate_on_submit():
            name = form.name.data
            subject = form.subject.data
            conn = get_db()
            cur = conn.cursor()
            cur.execute("""
                UPDATE lesson_groups
                SET group_name = %s, group_subject = %s
                WHERE group_id = %s
            """, (name, subject, id))
            conn.commit()
            cur.close()
            return redirect('/LessonGroupPage')
        return render_template('UpdateLessonGroup.html', form = form, SH = SH, oldData = oldData)
    elif what == "students":
        form = update_student_Data_form()
        conn = get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM students WHERE student_id = %s', (id,))
        result = cur.fetchall()
        cur.close()
        if not result:
            return redirect('/StudentPage')
        oldData = result[0]
        if form.validate_on_submit():
            name = form.name.data
            birthday = form.birthday.data
            studentClass = form.Class.data
            conn = get_db()
            cur = conn.cursor()
            cur.execute("""
                UPDATE students
                SET student_name = %s, student_birthday = %s, student_class = %s
                WHERE student_id = %s
            """, (name, birthday, studentClass, id))
            conn.commit()
            cur.close()
            return redirect('/StudentPage')
        return render_template('UpdateStudent.html', form = form, SH = SH, oldData = oldData)
    elif what == "devices":
        form = update_device_form()
        conn = get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM devices WHERE device_token = %s', (id,))
        result = cur.fetchall()
        cur.close()
        if not result:
            return redirect('/DevicePage')
        oldData = result[0]
        if form.validate_on_submit():
            type = form.type.data
            version = form.version.data
            author = form.author.data
            location = form.location.data
            conn = get_db()
            cur = conn.cursor()
            cur.execute("""
                UPDATE devices
                SET device_type = %s, device_version = %s, device_author = %s, device_location = %s
                WHERE device_token = %s
            """, (type, version, author, location, id))
            conn.commit()
            cur.close()
            return redirect('/DevicePage')
        return render_template('UpdateDevice.html', form = form, SH = SH, oldData = oldData)
    elif what == "lessons":
        form = update_lesson_form()
        conn = get_db()
        cur = conn.cursor()
        cur.execute('SELECT * FROM lessons WHERE lesson_id = %s', (id,))
        result = cur.fetchall()
        cur.close()
        if not result:
            return redirect('/LessonPage')
        oldData = result[0]
        if form.validate_on_submit():
            name = form.name.data
            start = form.start.data
            end = form.end.data
            group = form.group.data
            teacher = form.teacher.data
            location = form.location.data
            conn = get_db()
            cur = conn.cursor()
            cur.execute("""
                UPDATE lessons
                SET lesson_name = %s, lesson_start = %s, lesson_end = %s, lesson_group = %s, lesson_teacher = %s, lesson_location = %s
                WHERE lesson_id = %s
            """, (name, start, end, group, teacher, location, id))
            conn.commit()
            cur.close()
            return redirect('/LessonPage')
        return render_template('UpdateLesson.html', form = form, SH = SH, oldData = oldData)

@app.route('/UpdateAccout/<int:id>')
def updateAccout(id):
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    form = Create_Accout_form()
    if form.validate_on_submit():
        accName = form.name.data
        accPass = form.password.data
        accType = form.type.data
        accPerson = form.personId.data
        encrypassword = bcrypt.generate_password_hash(accPass)
        conn = get_db()
        cur = conn.cursor()
        if accType == "Admin":
            cur.execute("""
                UPDATE accounts
                SET account_name = %s, account_password = %s, account_isAdmin = %s
                WHERE account_name = %s
            """, (accName, encrypassword, True, accName))
            conn.commit()
        elif accType == "Student":
            cur.execute("""
                UPDATE accounts
                SET account_name = %s, account_password = %s, student_id = %s
                WHERE account_name = %s
            """, (accName, encrypassword, accPerson, accName))
            conn.commit()
        elif accType == "Teacher":
            cur.execute("""
                UPDATE accounts
                SET account_name = %s, account_password = %s, teacher_id = %s
                WHERE account_name = %s
            """, (accName, encrypassword, accPerson, accName))
            conn.commit()
        cur.close()
        return redirect('/login')
    return render_template('UpdateAccout.html', form = form, SH = SH)

#========================some QOL function============================

# xem profile
# Profile: done
# MyRollcall: done
# MyLessons: MySubject.html
# MyLessonsRollcall: MyLessonsRollcall.html
@app.route('/Profile')
def Profile():
    if not SH.isLogOn():
        return redirect('/login')
    id = SH.getPersonId()
    profileData = {}
    conn = get_db()
    cur = conn.cursor()
    if SH.getType() == "Student":
        cur.execute('SELECT student_name, student_birthday, student_class FROM students WHERE student_id = %s',(id,))
        result = cur.fetchall()
        if not result:
            return redirect('/login')
        row = result[0]
        cur.close()
        profileData['id'] = id
        profileData['name'] = row[0]
        profileData['birthday'] = row[1]
        profileData['class'] = row[2]
        return render_template('StudentProfile.html', profileData = profileData, SH = SH)
    if SH.getType() == "Teacher":
        cur.execute('SELECT teacher_name FROM teachers WHERE teacher_id = %s',(id,))
        result = cur.fetchall()
        if not result:
            return redirect('/login')
        row = result[0]
        cur.close()
        profileData['id'] = id
        profileData['name'] = row[0]
        return render_template('TeacherProfile.html', profileData = profileData, SH = SH)
    if SH.getType() == "Admin":
        return render_template('AdminProfile.html', SH = SH)
    return redirect('/')
        

# dành cho học sinh xem kết quả điểm danh của mình
@app.route('/MyRollcall')
def MyRollcall():
    if not SH.isLogOn():
        return redirect('/login')
    if SH.getType() == "Student":
        id = SH.getPersonId()
        profileData = {}
        conn = get_db()
        cur = conn.cursor()
        cur.execute('SELECT student_name, student_birthday, student_class FROM students WHERE student_id = %s',(id,))
        result = cur.fetchall()
        if not result:
            return redirect('/')
        row = result[0]
        profileData['id'] = id
        profileData['name'] = row[0]
        profileData['birthday'] = row[1]
        profileData['class'] = row[2]
        cur.execute("""
            SELECT rollcall.rollcall_location, students.student_name, subjects.subject_name, lessons.lesson_name, rollcall.rollcall_time
            FROM rollcall
            JOIN students ON rollcall.rollcall_student = students.student_id
            JOIN subjects ON rollcall.rollcall_subject = subjects.subject_id
            JOIN lessons ON rollcall.rollcall_lesson = lessons.lesson_id
            WHERE rollcall.rollcall_student = %s
        """, (SH.getPersonId(),))
        rows = cur.fetchall()
        cur.close()
        return render_template('StudentRollCall.html', rollcalls = rows, SH = SH, profileData = profileData)
    return redirect('/')


# dành cho giáo viên để quản lý sinh viên trong lớp mình chủ nhiệm
@app.route('/MyLessons')
def mylessons(id):
    if not SH.isLogOn():
        return redirect('/login')
    if SH.getType() == "Teacher":
        teacherId = SH.getPersonId()
        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
            SELECT 
                lessons.lesson_name, 
                lessons.lesson_start, 
                lessons.lesson_end, 
                lesson_groups.group_name, 
                subjects.subject_name, 
                teachers.teacher_id, 
                lessons.lesson_id
            FROM lessons
            JOIN teachers ON lessons.lesson_teacher = teachers.teacher_id
            JOIN lesson_groups ON lessons.lesson_group = lesson_groups.group_id
            JOIN subjects ON lesson_groups.group_subject = subjects.subject_id
            WHERE lessons.lesson_teacher = %s
        """, (teacherId,))
        rows = cur.fetchall()
        cur.close()
        return render_template('MyLesson.html', lessons = rows, SH = SH)
    return redirect('/')

@app.route('/MyLessons/rollcall/<string:id>')
def MyLessonsRollcall(id):
    if not SH.isLogOn():
        return redirect('/login')
    if SH.getType() == "Teacher":
        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
            SELECT rollcall.rollcall_location, students.student_name, subjects.subject_name, rollcall.rollcall_time, lessons.lesson_name
            FROM rollcall
            JOIN students ON rollcall.rollcall_student = students.student_id
            JOIN subjects ON rollcall.rollcall_subject = subjects.subject_id
            JOIN lessons ON rollcall.rollcall_lesson = lessons.lesson_id
            WHERE rollcall.rollcall_lesson = %s
        """, (id,))
        rows = cur.fetchall()
        cur.close()
        return render_template('MyLessonsRollcall.html', rows = rows, SH = SH)
    return redirect('/')
    



#=============================online rollcall=======================

def generate_frames():
    while True:
        frame = camera.get_frame()
        if frame is None:
            break

        yield (b'--frame\r\n'
              b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
        time.sleep(0.1)

# điểm danh bằng webcam, chỉ dành cho giáo viên, cần có id thiết bị và cần biết buổi học cụ thể
@app.route('/rollcallDevice/<string:teacherId>')
def rollcallOnline(teacherId):
    if not SH.isLogOn():
        return redirect('/login')
    if SH.getType() == "Teacher":
        conn = get_db()
        cur = conn.cursor()
        cur.execute('SELECT device_token, device_type, device_version, device_location FROM devices WHERE device_author = %s',(teacherId,))
        result = cur.fetchall()
        if not result:
            return redirect('/Profile')
        data = result[0]

        token = data[0]
        type = data[1]
        version = data[2]
        location = data[3]

        camera.start()
        print('connect socket server')
        camera.set_token(token,type,version,location)
        print(f'set token:{token},{type},{version},{location}')
        camera.connect_server()
        print('connected')

        return render_template('stream.html')
    return redirect('/Profile')

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/stop_stream', methods=['POST'])
def stop_stream():
    camera.stop()  # Dừng camera và đóng socket
    return 'stopped'


@app.route('/response')
def get_response():
    pack = camera.response.split(';')
    if len(pack) < 2:
        return jsonify({"response": "wrong response"})
    command = pack[0]
    value = pack[1].split(",")
    if len(value) < 2:
        return jsonify({"response": "wrong response"})
    rep = value[0]
    id = value[1]
    acceptRep = ["successfullAtendence", "studentAlreadyArived", "studentShouldNotBeHereNow"]
    if not command == "idfound" or not rep in acceptRep:
        return jsonify({"response": "wrong response"})
    match rep:
        case "successfullAtendence":
            res = f"new student arive: {id}"
        case "studentAlreadyArived":
            res = f"student {id} already arive"
        case "studentShouldNotBeHereNow":
            res = f"Student {id} is not on the list."
        case _:
            res = f"unknow respond for id: {id}"
    return jsonify({"response": res})


@app.route('/resignFace',methods = ['POST','GET'])
def resignFace():
    if not SH.isLogOn() or not SH.isAdmin():
        return redirect('/login')
    form = UploadForm()
    if form.validate_on_submit():
        print("hellooooo")
        img_bytes = form.image.data.read()
        studentId= form.id.data
        print("hello")
        communication.sendFace("","",studentId, img_bytes)
        print("hi")
        return redirect('/resignFace')
    return render_template('FaceResign.html', form = form, SH = SH)
#-------------------------------------------MAIN RUN -------------------------------------------

if __name__ == "__main__":
    app.run(debug = True, host = serverIP, port  = 5002) 
# host = '0.0.0.0', port = '5000'
