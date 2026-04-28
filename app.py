import os
from flask import Flask, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from config import Config
from datetime import datetime, timedelta
from extensions import db, login_manager

app = Flask(__name__)
app.config.from_object(Config)

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db.init_app(app)
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = '请先登录后再访问此页面'

from models import User, Community, MedicalStaff, Child, GrowthStandard, PhysicalExamination, Reminder, VaccinationSchedule

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

@app.route('/')
@login_required
def index():
    from datetime import date
    from routes.vaccinations import update_reminder_status
    
    child_count = Child.query.filter_by(is_active=True).count()
    exam_count = PhysicalExamination.query.count()
    community_count = Community.query.filter_by(is_active=True).count()
    staff_count = MedicalStaff.query.filter_by(is_active=True).count()
    
    recent_exams = PhysicalExamination.query.order_by(
        PhysicalExamination.created_at.desc()
    ).limit(10).all()
    
    update_reminder_status()
    
    today = date.today()
    upcoming_reminders = Reminder.query.filter(
        Reminder.status.in_(['pending', 'upcoming', 'overdue'])
    ).order_by(
        Reminder.due_date
    ).limit(10).all()
    
    pending_count = Reminder.query.filter_by(status='pending').count()
    upcoming_count = Reminder.query.filter_by(status='upcoming').count()
    overdue_count = Reminder.query.filter_by(status='overdue').count()
    
    return render_template('index.html', 
                          child_count=child_count,
                          exam_count=exam_count,
                          community_count=community_count,
                          staff_count=staff_count,
                          recent_exams=recent_exams,
                          upcoming_reminders=upcoming_reminders,
                          pending_count=pending_count,
                          upcoming_count=upcoming_count,
                          overdue_count=overdue_count,
                          today=today)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password) and user.is_active:
            login_user(user)
            flash('登录成功！', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        else:
            flash('用户名或密码错误', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('您已成功退出登录', 'info')
    return redirect(url_for('login'))

from routes import children, examinations, statistics, settings, vaccinations, clinics

app.register_blueprint(children.bp)
app.register_blueprint(examinations.bp)
app.register_blueprint(statistics.bp)
app.register_blueprint(settings.bp)
app.register_blueprint(vaccinations.bp)
app.register_blueprint(clinics.bp)

def create_admin():
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(
            username='admin',
            real_name='系统管理员',
            role='admin'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        
        default_community = Community(
            name='默认社区卫生服务中心',
            address='请设置社区地址'
        )
        db.session.add(default_community)
        db.session.commit()
        print('管理员账户已创建: admin / admin123')

@app.context_processor
def inject_now():
    return {'now': datetime.now()}

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        create_admin()
    app.run(debug=True, host='0.0.0.0', port=5000)
