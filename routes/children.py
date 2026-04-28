import os
from flask import Blueprint, render_template, redirect, url_for, flash, request, send_from_directory, current_app
from flask_login import login_required
from werkzeug.utils import secure_filename
from datetime import datetime, date
from extensions import db
from models import Child, Community, PhysicalExamination
from utils.security import sanitize_search_query, validate_name, validate_id_card, validate_phone, validate_text, parse_date_safe, validate_date

bp = Blueprint('children', __name__, url_prefix='/children')

@bp.route('/')
@login_required
def list():
    page = request.args.get('page', 1, type=int)
    per_page = current_app.config['PAGE_SIZE']
    
    name = sanitize_search_query(request.args.get('name', ''))
    start_date = sanitize_search_query(request.args.get('start_date', ''))
    end_date = sanitize_search_query(request.args.get('end_date', ''))
    gender = sanitize_search_query(request.args.get('gender', ''))
    
    query = Child.query.filter_by(is_active=True)
    
    if name:
        query = query.filter(Child.name.like(f'%{name}%'))
    if gender:
        query = query.filter_by(gender=gender)
    
    start_date_obj = parse_date_safe(start_date)
    if start_date_obj:
        query = query.filter(Child.birth_date >= start_date_obj)
    
    end_date_obj = parse_date_safe(end_date)
    if end_date_obj:
        query = query.filter(Child.birth_date <= end_date_obj)
    
    pagination = query.order_by(Child.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
    children = pagination.items
    
    return render_template('children/list.html', 
                          children=children,
                          pagination=pagination,
                          name=name,
                          start_date=start_date,
                          end_date=end_date,
                          gender=gender)

@bp.route('/<int:child_id>')
@login_required
def detail(child_id):
    child = Child.query.get_or_404(child_id)
    examinations = PhysicalExamination.query.filter_by(child_id=child_id).order_by(
        PhysicalExamination.exam_date.desc()
    ).all()
    
    today = date.today()
    birth_date = child.birth_date
    age_months = (today.year - birth_date.year) * 12 + (today.month - birth_date.month)
    age_years = age_months // 12
    age_months_remaining = age_months % 12
    
    from models import VaccinationRecord, Reminder
    
    vaccination_records = VaccinationRecord.query.filter_by(
        child_id=child_id,
        is_valid=True
    ).order_by(VaccinationRecord.vaccination_date.desc()).limit(5).all()
    
    upcoming_reminders = Reminder.query.filter(
        Reminder.child_id == child_id,
        Reminder.status.in_(['pending', 'upcoming', 'overdue'])
    ).order_by(Reminder.due_date).all()
    
    return render_template('children/detail.html', 
                          child=child,
                          examinations=examinations,
                          age_years=age_years,
                          age_months=age_months,
                          age_months_remaining=age_months_remaining,
                          vaccination_records=vaccination_records,
                          upcoming_reminders=upcoming_reminders,
                          today=today)

@bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    communities = Community.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        gender = request.form.get('gender', '')
        birth_date_str = request.form.get('birth_date', '')
        birth_weight = request.form.get('birth_weight', type=float)
        birth_height = request.form.get('birth_height', type=float)
        ethnicity = request.form.get('ethnicity', '')
        id_card = request.form.get('id_card', '').strip()
        address = request.form.get('address', '')
        phone = request.form.get('phone', '')
        father_name = request.form.get('father_name', '')
        father_phone = request.form.get('father_phone', '')
        mother_name = request.form.get('mother_name', '')
        mother_phone = request.form.get('mother_phone', '')
        guardian_name = request.form.get('guardian_name', '')
        guardian_phone = request.form.get('guardian_phone', '')
        community_id = request.form.get('community_id', type=int)
        remarks = request.form.get('remarks', '')
        
        if not name or not gender or not birth_date_str:
            flash('请填写必填项', 'danger')
            return render_template('children/form.html', 
                                  communities=communities,
                                  child=None)
        
        is_valid, result = validate_date(birth_date_str, allow_empty=False)
        if not is_valid:
            flash(result, 'danger')
            return render_template('children/form.html', 
                                  communities=communities,
                                  child=None)
        
        birth_date = result
        
        if id_card:
            existing = Child.query.filter_by(id_card=id_card).first()
            if existing:
                flash('该身份证号已存在', 'danger')
                return render_template('children/form.html', 
                                      communities=communities,
                                      child=None)
        
        child = Child(
            name=name,
            gender=gender,
            birth_date=birth_date,
            birth_weight=birth_weight,
            birth_height=birth_height,
            ethnicity=ethnicity,
            id_card=id_card if id_card else None,
            address=address,
            phone=phone,
            father_name=father_name,
            father_phone=father_phone,
            mother_name=mother_name,
            mother_phone=mother_phone,
            guardian_name=guardian_name,
            guardian_phone=guardian_phone,
            community_id=community_id,
            remarks=remarks
        )
        
        child.child_no = f'CH{datetime.now().strftime("%Y%m%d%H%M%S")}'
        
        if 'photo' in request.files:
            file = request.files['photo']
            if file and file.filename:
                if '.' in file.filename:
                    ext = file.filename.rsplit('.', 1)[1].lower()
                    if ext in current_app.config['ALLOWED_EXTENSIONS']:
                        filename = secure_filename(f'{child.child_no}.{ext}')
                        file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], filename))
                        child.photo = filename
        
        db.session.add(child)
        db.session.commit()
        
        flash('儿童档案添加成功', 'success')
        return redirect(url_for('children.list'))
    
    return render_template('children/form.html', 
                          communities=communities,
                          child=None)

@bp.route('/<int:child_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(child_id):
    child = Child.query.get_or_404(child_id)
    communities = Community.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        child.name = request.form.get('name', '').strip()
        child.gender = request.form.get('gender', '')
        birth_date_str = request.form.get('birth_date', '')
        child.birth_weight = request.form.get('birth_weight', type=float)
        child.birth_height = request.form.get('birth_height', type=float)
        child.ethnicity = request.form.get('ethnicity', '')
        child.id_card = request.form.get('id_card', '').strip() or None
        child.address = request.form.get('address', '')
        child.phone = request.form.get('phone', '')
        child.father_name = request.form.get('father_name', '')
        child.father_phone = request.form.get('father_phone', '')
        child.mother_name = request.form.get('mother_name', '')
        child.mother_phone = request.form.get('mother_phone', '')
        child.guardian_name = request.form.get('guardian_name', '')
        child.guardian_phone = request.form.get('guardian_phone', '')
        child.community_id = request.form.get('community_id', type=int)
        child.remarks = request.form.get('remarks', '')
        
        if not child.name or not child.gender or not birth_date_str:
            flash('请填写必填项', 'danger')
            return render_template('children/form.html', 
                                  communities=communities,
                                  child=child)
        
        is_valid, result = validate_date(birth_date_str, allow_empty=False)
        if not is_valid:
            flash(result, 'danger')
            return render_template('children/form.html', 
                                  communities=communities,
                                  child=child)
        
        child.birth_date = result
        
        if 'photo' in request.files:
            file = request.files['photo']
            if file and file.filename:
                if '.' in file.filename:
                    ext = file.filename.rsplit('.', 1)[1].lower()
                    if ext in current_app.config['ALLOWED_EXTENSIONS']:
                        if child.photo:
                            old_photo = os.path.join(current_app.config['UPLOAD_FOLDER'], child.photo)
                            if os.path.exists(old_photo):
                                os.remove(old_photo)
                        
                        filename = secure_filename(f'{child.child_no}.{ext}')
                        file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], filename))
                        child.photo = filename
        
        db.session.commit()
        flash('儿童档案更新成功', 'success')
        return redirect(url_for('children.detail', child_id=child.id))
    
    return render_template('children/form.html', 
                          communities=communities,
                          child=child)

@bp.route('/<int:child_id>/delete', methods=['POST'])
@login_required
def delete(child_id):
    child = Child.query.get_or_404(child_id)
    child.is_active = False
    db.session.commit()
    flash('儿童档案已删除', 'success')
    return redirect(url_for('children.list'))

@bp.route('/photo/<filename>')
@login_required
def get_photo(filename):
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)
