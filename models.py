from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db, login_manager

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    real_name = db.Column(db.String(80))
    role = db.Column(db.String(20), default='staff')
    community_id = db.Column(db.Integer, db.ForeignKey('communities.id'))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Community(db.Model):
    __tablename__ = 'communities'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    address = db.Column(db.String(200))
    contact_person = db.Column(db.String(80))
    contact_phone = db.Column(db.String(20))
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    children = db.relationship('Child', backref='community', lazy='dynamic')
    medical_staff = db.relationship('MedicalStaff', backref='community', lazy='dynamic')

class MedicalStaff(db.Model):
    __tablename__ = 'medical_staff'
    
    id = db.Column(db.Integer, primary_key=True)
    staff_no = db.Column(db.String(20), unique=True)
    name = db.Column(db.String(80), nullable=False)
    gender = db.Column(db.String(10))
    title = db.Column(db.String(50))
    department = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    community_id = db.Column(db.Integer, db.ForeignKey('communities.id'))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Child(db.Model):
    __tablename__ = 'children'
    
    id = db.Column(db.Integer, primary_key=True)
    child_no = db.Column(db.String(20), unique=True)
    name = db.Column(db.String(80), nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    birth_date = db.Column(db.Date, nullable=False)
    birth_weight = db.Column(db.Float)
    birth_height = db.Column(db.Float)
    ethnicity = db.Column(db.String(50))
    id_card = db.Column(db.String(18), unique=True)
    address = db.Column(db.String(200))
    phone = db.Column(db.String(20))
    father_name = db.Column(db.String(80))
    father_phone = db.Column(db.String(20))
    mother_name = db.Column(db.String(80))
    mother_phone = db.Column(db.String(20))
    guardian_name = db.Column(db.String(80))
    guardian_phone = db.Column(db.String(20))
    photo = db.Column(db.String(200))
    community_id = db.Column(db.Integer, db.ForeignKey('communities.id'))
    remarks = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    physical_examinations = db.relationship('PhysicalExamination', backref='child', lazy='dynamic', cascade='all, delete-orphan')

class GrowthStandard(db.Model):
    __tablename__ = 'growth_standards'
    
    id = db.Column(db.Integer, primary_key=True)
    age_type = db.Column(db.String(20), nullable=False)
    age_months = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    indicator = db.Column(db.String(20), nullable=False)
    p3 = db.Column(db.Float)
    p10 = db.Column(db.Float)
    p25 = db.Column(db.Float)
    p50 = db.Column(db.Float)
    p75 = db.Column(db.Float)
    p90 = db.Column(db.Float)
    p97 = db.Column(db.Float)
    sd_minus_3 = db.Column(db.Float)
    sd_minus_2 = db.Column(db.Float)
    sd_minus_1 = db.Column(db.Float)
    sd_0 = db.Column(db.Float)
    sd_plus_1 = db.Column(db.Float)
    sd_plus_2 = db.Column(db.Float)
    sd_plus_3 = db.Column(db.Float)
    source = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class PhysicalExamination(db.Model):
    __tablename__ = 'physical_examinations'
    
    id = db.Column(db.Integer, primary_key=True)
    exam_date = db.Column(db.Date, nullable=False)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False)
    
    weight = db.Column(db.Float)
    height = db.Column(db.Float)
    head_circumference = db.Column(db.Float)
    chest_circumference = db.Column(db.Float)
    arm_circumference = db.Column(db.Float)
    
    weight_evaluation = db.Column(db.String(20))
    height_evaluation = db.Column(db.String(20))
    weight_for_height_evaluation = db.Column(db.String(20))
    bmi = db.Column(db.Float)
    bmi_evaluation = db.Column(db.String(20))
    
    skin_color = db.Column(db.String(100))
    lymph_nodes = db.Column(db.String(100))
    head_face = db.Column(db.String(100))
    eyes = db.Column(db.String(100))
    ears = db.Column(db.String(100))
    nose = db.Column(db.String(100))
    oral_cavity = db.Column(db.String(100))
    neck = db.Column(db.String(100))
    chest = db.Column(db.String(100))
    lungs = db.Column(db.String(100))
    heart = db.Column(db.String(100))
    abdomen = db.Column(db.String(100))
    spine = db.Column(db.String(100))
    limbs = db.Column(db.String(100))
    external_genitalia = db.Column(db.String(100))
    neurological = db.Column(db.String(100))
    
    hemoglobin = db.Column(db.Float)
    hemoglobin_evaluation = db.Column(db.String(20))
    other_lab_tests = db.Column(db.Text)
    
    nutritional_status = db.Column(db.String(50))
    feeding_guidance = db.Column(db.Text)
    disease_prevention = db.Column(db.Text)
    development_guidance = db.Column(db.Text)
    referral_suggestion = db.Column(db.Text)
    
    examiner_id = db.Column(db.Integer, db.ForeignKey('medical_staff.id'))
    examiner_name = db.Column(db.String(80))
    remarks = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))
