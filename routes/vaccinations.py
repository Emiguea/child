from datetime import datetime, date, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, make_response
from flask_login import login_required
from extensions import db
from models import Child, Vaccine, VaccinationSchedule, VaccinationRecord, Reminder, MedicalStaff, VaccineAlternative, VaccineInventory, Community
from utils.security import sanitize_search_query, sanitize_input, validate_text, parse_date_safe, validate_date
from utils.pdf_generator import generate_vaccination_certificate_pdf

bp = Blueprint('vaccinations', __name__, url_prefix='/vaccinations')

def calculate_age_months(birth_date, reference_date):
    return (reference_date.year - birth_date.year) * 12 + (reference_date.month - birth_date.month)

def calculate_due_date(birth_date, schedule):
    from dateutil.relativedelta import relativedelta
    due_date = birth_date + relativedelta(months=schedule.age_months)
    return due_date

def generate_reminders_for_child(child):
    today = date.today()
    age_months = calculate_age_months(child.birth_date, today)
    
    active_schedules = VaccinationSchedule.query.filter_by(is_active=True).order_by(
        VaccinationSchedule.age_months,
        VaccinationSchedule.dose_number
    ).all()
    
    for schedule in active_schedules:
        due_date = calculate_due_date(child.birth_date, schedule)
        
        existing_reminder = Reminder.query.filter_by(
            child_id=child.id,
            schedule_id=schedule.id,
            status='pending'
        ).first()
        
        if existing_reminder:
            continue
        
        existing_record = VaccinationRecord.query.filter_by(
            child_id=child.id,
            schedule_id=schedule.id,
            is_valid=True
        ).first()
        
        if existing_record:
            continue
        
        advance_days = 3
        reminder_date = due_date - timedelta(days=advance_days)
        
        if due_date >= today:
            reminder = Reminder(
                child_id=child.id,
                schedule_id=schedule.id,
                vaccine_id=schedule.vaccine_id,
                reminder_type='vaccination',
                due_date=due_date,
                advance_days=advance_days,
                reminder_date=reminder_date,
                status='pending',
                notification_method='系统提醒'
            )
            db.session.add(reminder)
    
    db.session.commit()

def update_reminder_status():
    today = date.today()
    
    pending_reminders = Reminder.query.filter_by(status='pending').all()
    
    for reminder in pending_reminders:
        if reminder.due_date < today:
            completed = VaccinationRecord.query.filter_by(
                child_id=reminder.child_id,
                schedule_id=reminder.schedule_id,
                is_valid=True
            ).first()
            
            if completed:
                reminder.status = 'completed'
            else:
                reminder.status = 'overdue'
        elif reminder.reminder_date <= today:
            reminder.status = 'upcoming'
    
    db.session.commit()

@bp.route('/')
@login_required
def list():
    page = request.args.get('page', 1, type=int)
    per_page = current_app.config.get('PAGE_SIZE', 20)
    
    child_name = sanitize_search_query(request.args.get('child_name', ''))
    vaccine_name = sanitize_search_query(request.args.get('vaccine_name', ''))
    start_date = sanitize_search_query(request.args.get('start_date', ''))
    end_date = sanitize_search_query(request.args.get('end_date', ''))
    
    query = VaccinationRecord.query.join(Child).join(Vaccine)
    
    if child_name:
        query = query.filter(Child.name.like(f'%{child_name}%'))
    if vaccine_name:
        query = query.filter(Vaccine.name.like(f'%{vaccine_name}%'))
    
    start_date_obj = parse_date_safe(start_date)
    if start_date_obj:
        query = query.filter(VaccinationRecord.vaccination_date >= start_date_obj)
    
    end_date_obj = parse_date_safe(end_date)
    if end_date_obj:
        query = query.filter(VaccinationRecord.vaccination_date <= end_date_obj)
    
    pagination = query.order_by(VaccinationRecord.vaccination_date.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    records = pagination.items
    
    return render_template('vaccinations/list.html',
                          records=records,
                          pagination=pagination,
                          child_name=child_name,
                          vaccine_name=vaccine_name,
                          start_date=start_date,
                          end_date=end_date)

@bp.route('/child/<int:child_id>')
@login_required
def child_vaccinations(child_id):
    child = Child.query.get_or_404(child_id)
    
    records = VaccinationRecord.query.filter_by(
        child_id=child_id,
        is_valid=True
    ).order_by(VaccinationRecord.vaccination_date.desc()).all()
    
    generate_reminders_for_child(child)
    update_reminder_status()
    
    pending_reminders = Reminder.query.filter_by(
        child_id=child_id
    ).filter(Reminder.status.in_(['pending', 'upcoming'])).order_by(
        Reminder.due_date
    ).all()
    
    today = date.today()
    age_months = calculate_age_months(child.birth_date, today)
    
    return render_template('vaccinations/child_vaccinations.html',
                          child=child,
                          records=records,
                          pending_reminders=pending_reminders,
                          age_months=age_months)

@bp.route('/child/<int:child_id>/add', methods=['GET', 'POST'])
@login_required
def add_record(child_id):
    child = Child.query.get_or_404(child_id)
    vaccines = Vaccine.query.filter_by(is_active=True).all()
    schedules = VaccinationSchedule.query.filter_by(is_active=True).all()
    medical_staff = MedicalStaff.query.filter_by(is_active=True).all()
    
    today = date.today()
    age_months = calculate_age_months(child.birth_date, today)
    
    if request.method == 'POST':
        vaccine_id = request.form.get('vaccine_id', type=int)
        schedule_id = request.form.get('schedule_id', type=int)
        vaccination_date_str = request.form.get('vaccination_date', '')
        dose_number = request.form.get('dose_number', type=int, default=1)
        batch_number = request.form.get('batch_number', '').strip()
        manufacturer = request.form.get('manufacturer', '').strip()
        vaccination_site = request.form.get('vaccination_site', '').strip()
        vaccinator_id = request.form.get('vaccinator_id', type=int)
        adverse_reaction = request.form.get('adverse_reaction', '').strip()
        remarks = request.form.get('remarks', '').strip()
        
        if not vaccine_id or not vaccination_date_str:
            flash('请填写必填项', 'danger')
            return render_template('vaccinations/form.html',
                                  child=child,
                                  vaccines=vaccines,
                                  schedules=schedules,
                                  medical_staff=medical_staff,
                                  record=None,
                                  today=today)
        
        is_valid, result = validate_date(vaccination_date_str, allow_empty=False)
        if not is_valid:
            flash(result, 'danger')
            return render_template('vaccinations/form.html',
                                  child=child,
                                  vaccines=vaccines,
                                  schedules=schedules,
                                  medical_staff=medical_staff,
                                  record=None,
                                  today=today)
        
        vaccination_date = result
        vaccinator = MedicalStaff.query.get(vaccinator_id) if vaccinator_id else None
        
        record = VaccinationRecord(
            child_id=child.id,
            vaccine_id=vaccine_id,
            schedule_id=schedule_id,
            vaccination_date=vaccination_date,
            dose_number=dose_number,
            batch_number=batch_number,
            manufacturer=manufacturer or vaccine.manufacturer,
            vaccination_site=vaccination_site,
            vaccinator_id=vaccinator_id,
            vaccinator_name=vaccinator.name if vaccinator else '',
            adverse_reaction=adverse_reaction,
            remarks=remarks
        )
        
        db.session.add(record)
        
        if schedule_id:
            reminder = Reminder.query.filter_by(
                child_id=child.id,
                schedule_id=schedule_id,
                status='pending'
            ).first()
            if reminder:
                reminder.status = 'completed'
        
        db.session.commit()
        
        flash('接种记录添加成功', 'success')
        return redirect(url_for('vaccinations.child_vaccinations', child_id=child.id))
    
    return render_template('vaccinations/form.html',
                          child=child,
                          vaccines=vaccines,
                          schedules=schedules,
                          medical_staff=medical_staff,
                          record=None,
                          today=today)

@bp.route('/record/<int:record_id>')
@login_required
def record_detail(record_id):
    record = VaccinationRecord.query.get_or_404(record_id)
    return render_template('vaccinations/detail.html', record=record)

@bp.route('/record/<int:record_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_record(record_id):
    record = VaccinationRecord.query.get_or_404(record_id)
    child = record.child
    vaccines = Vaccine.query.filter_by(is_active=True).all()
    schedules = VaccinationSchedule.query.filter_by(is_active=True).all()
    medical_staff = MedicalStaff.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        vaccine_id = request.form.get('vaccine_id', type=int)
        schedule_id = request.form.get('schedule_id', type=int)
        vaccination_date_str = request.form.get('vaccination_date', '')
        dose_number = request.form.get('dose_number', type=int, default=1)
        batch_number = request.form.get('batch_number', '').strip()
        manufacturer = request.form.get('manufacturer', '').strip()
        vaccination_site = request.form.get('vaccination_site', '').strip()
        vaccinator_id = request.form.get('vaccinator_id', type=int)
        adverse_reaction = request.form.get('adverse_reaction', '').strip()
        remarks = request.form.get('remarks', '').strip()
        
        if not vaccine_id or not vaccination_date_str:
            flash('请填写必填项', 'danger')
            return render_template('vaccinations/form.html',
                                  child=child,
                                  vaccines=vaccines,
                                  schedules=schedules,
                                  medical_staff=medical_staff,
                                  record=record)
        
        is_valid, result = validate_date(vaccination_date_str, allow_empty=False)
        if not is_valid:
            flash(result, 'danger')
            return render_template('vaccinations/form.html',
                                  child=child,
                                  vaccines=vaccines,
                                  schedules=schedules,
                                  medical_staff=medical_staff,
                                  record=record)
        
        record.vaccination_date = result
        vaccinator = MedicalStaff.query.get(vaccinator_id) if vaccinator_id else None
        
        record.vaccine_id = vaccine_id
        record.schedule_id = schedule_id
        record.dose_number = dose_number
        record.batch_number = batch_number
        record.manufacturer = manufacturer or vaccine.manufacturer
        record.vaccination_site = vaccination_site
        record.vaccinator_id = vaccinator_id
        record.vaccinator_name = vaccinator.name if vaccinator else ''
        record.adverse_reaction = adverse_reaction
        record.remarks = remarks
        
        db.session.commit()
        flash('接种记录更新成功', 'success')
        return redirect(url_for('vaccinations.record_detail', record_id=record.id))
    
    return render_template('vaccinations/form.html',
                          child=child,
                          vaccines=vaccines,
                          schedules=schedules,
                          medical_staff=medical_staff,
                          record=record)

@bp.route('/record/<int:record_id>/delete', methods=['POST'])
@login_required
def delete_record(record_id):
    record = VaccinationRecord.query.get_or_404(record_id)
    child_id = record.child_id
    record.is_valid = False
    db.session.commit()
    flash('接种记录已删除', 'success')
    return redirect(url_for('vaccinations.child_vaccinations', child_id=child_id))

@bp.route('/vaccines')
@login_required
def vaccine_list():
    page = request.args.get('page', 1, type=int)
    per_page = current_app.config.get('PAGE_SIZE', 20)
    
    name = sanitize_search_query(request.args.get('name', ''))
    vaccine_type = sanitize_search_query(request.args.get('vaccine_type', ''))
    
    query = Vaccine.query
    
    if name:
        query = query.filter(Vaccine.name.like(f'%{name}%'))
    if vaccine_type:
        query = query.filter_by(vaccine_type=vaccine_type)
    
    pagination = query.order_by(Vaccine.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    vaccines = pagination.items
    
    return render_template('vaccinations/vaccine_list.html',
                          vaccines=vaccines,
                          pagination=pagination,
                          name=name,
                          vaccine_type=vaccine_type)

@bp.route('/vaccines/add', methods=['GET', 'POST'])
@login_required
def add_vaccine():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        code = request.form.get('code', '').strip()
        vaccine_type = request.form.get('vaccine_type', '一类')
        manufacturer = request.form.get('manufacturer', '').strip()
        description = request.form.get('description', '').strip()
        dosage = request.form.get('dosage', '').strip()
        route = request.form.get('route', '').strip()
        contraindications = request.form.get('contraindications', '').strip()
        adverse_reactions = request.form.get('adverse_reactions', '').strip()
        
        if not name:
            flash('请填写疫苗名称', 'danger')
            return render_template('vaccinations/vaccine_form.html', vaccine=None)
        
        if code:
            existing = Vaccine.query.filter_by(code=code).first()
            if existing:
                flash('疫苗编码已存在', 'danger')
                return render_template('vaccinations/vaccine_form.html', vaccine=None)
        
        vaccine = Vaccine(
            name=name,
            code=code if code else None,
            vaccine_type=vaccine_type,
            manufacturer=manufacturer,
            description=description,
            dosage=dosage,
            route=route,
            contraindications=contraindications,
            adverse_reactions=adverse_reactions
        )
        
        db.session.add(vaccine)
        db.session.commit()
        flash('疫苗添加成功', 'success')
        return redirect(url_for('vaccinations.vaccine_list'))
    
    return render_template('vaccinations/vaccine_form.html', vaccine=None)

@bp.route('/vaccines/<int:vaccine_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_vaccine(vaccine_id):
    vaccine = Vaccine.query.get_or_404(vaccine_id)
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        code = request.form.get('code', '').strip()
        vaccine_type = request.form.get('vaccine_type', '一类')
        manufacturer = request.form.get('manufacturer', '').strip()
        description = request.form.get('description', '').strip()
        dosage = request.form.get('dosage', '').strip()
        route = request.form.get('route', '').strip()
        contraindications = request.form.get('contraindications', '').strip()
        adverse_reactions = request.form.get('adverse_reactions', '').strip()
        
        if not name:
            flash('请填写疫苗名称', 'danger')
            return render_template('vaccinations/vaccine_form.html', vaccine=vaccine)
        
        if code and code != vaccine.code:
            existing = Vaccine.query.filter_by(code=code).first()
            if existing and existing.id != vaccine.id:
                flash('疫苗编码已存在', 'danger')
                return render_template('vaccinations/vaccine_form.html', vaccine=vaccine)
        
        vaccine.name = name
        vaccine.code = code if code else None
        vaccine.vaccine_type = vaccine_type
        vaccine.manufacturer = manufacturer
        vaccine.description = description
        vaccine.dosage = dosage
        vaccine.route = route
        vaccine.contraindications = contraindications
        vaccine.adverse_reactions = adverse_reactions
        
        db.session.commit()
        flash('疫苗更新成功', 'success')
        return redirect(url_for('vaccinations.vaccine_list'))
    
    return render_template('vaccinations/vaccine_form.html', vaccine=vaccine)

@bp.route('/vaccines/<int:vaccine_id>/toggle', methods=['POST'])
@login_required
def toggle_vaccine(vaccine_id):
    vaccine = Vaccine.query.get_or_404(vaccine_id)
    vaccine.is_active = not vaccine.is_active
    db.session.commit()
    flash(f'疫苗已{"启用" if vaccine.is_active else "禁用"}', 'success')
    return redirect(url_for('vaccinations.vaccine_list'))

@bp.route('/schedules')
@login_required
def schedule_list():
    page = request.args.get('page', 1, type=int)
    per_page = current_app.config.get('PAGE_SIZE', 20)
    
    vaccine_name = sanitize_search_query(request.args.get('vaccine_name', ''))
    age_months = request.args.get('age_months', type=int)
    
    query = VaccinationSchedule.query.join(Vaccine)
    
    if vaccine_name:
        query = query.filter(Vaccine.name.like(f'%{vaccine_name}%'))
    if age_months is not None:
        query = query.filter_by(age_months=age_months)
    
    pagination = query.order_by(
        VaccinationSchedule.age_months,
        VaccinationSchedule.priority
    ).paginate(page=page, per_page=per_page, error_out=False)
    schedules = pagination.items
    
    return render_template('vaccinations/schedule_list.html',
                          schedules=schedules,
                          pagination=pagination,
                          vaccine_name=vaccine_name,
                          age_months=age_months)

@bp.route('/schedules/add', methods=['GET', 'POST'])
@login_required
def add_schedule():
    vaccines = Vaccine.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        vaccine_id = request.form.get('vaccine_id', type=int)
        dose_number = request.form.get('dose_number', type=int, default=1)
        age_months = request.form.get('age_months', type=int)
        age_description = request.form.get('age_description', '').strip()
        interval_days = request.form.get('interval_days', type=int)
        is_booster = request.form.get('is_booster') == 'on'
        priority = request.form.get('priority', type=int, default=0)
        
        if not vaccine_id or age_months is None:
            flash('请填写必填项', 'danger')
            return render_template('vaccinations/schedule_form.html',
                                  vaccines=vaccines,
                                  schedule=None)
        
        schedule = VaccinationSchedule(
            vaccine_id=vaccine_id,
            dose_number=dose_number,
            age_months=age_months,
            age_description=age_description,
            interval_days=interval_days,
            is_booster=is_booster,
            priority=priority
        )
        
        db.session.add(schedule)
        db.session.commit()
        flash('免疫规划添加成功', 'success')
        return redirect(url_for('vaccinations.schedule_list'))
    
    return render_template('vaccinations/schedule_form.html',
                          vaccines=vaccines,
                          schedule=None)

@bp.route('/schedules/<int:schedule_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_schedule(schedule_id):
    schedule = VaccinationSchedule.query.get_or_404(schedule_id)
    vaccines = Vaccine.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        vaccine_id = request.form.get('vaccine_id', type=int)
        dose_number = request.form.get('dose_number', type=int, default=1)
        age_months = request.form.get('age_months', type=int)
        age_description = request.form.get('age_description', '').strip()
        interval_days = request.form.get('interval_days', type=int)
        is_booster = request.form.get('is_booster') == 'on'
        priority = request.form.get('priority', type=int, default=0)
        
        if not vaccine_id or age_months is None:
            flash('请填写必填项', 'danger')
            return render_template('vaccinations/schedule_form.html',
                                  vaccines=vaccines,
                                  schedule=schedule)
        
        schedule.vaccine_id = vaccine_id
        schedule.dose_number = dose_number
        schedule.age_months = age_months
        schedule.age_description = age_description
        schedule.interval_days = interval_days
        schedule.is_booster = is_booster
        schedule.priority = priority
        
        db.session.commit()
        flash('免疫规划更新成功', 'success')
        return redirect(url_for('vaccinations.schedule_list'))
    
    return render_template('vaccinations/schedule_form.html',
                          vaccines=vaccines,
                          schedule=schedule)

@bp.route('/schedules/<int:schedule_id>/toggle', methods=['POST'])
@login_required
def toggle_schedule(schedule_id):
    schedule = VaccinationSchedule.query.get_or_404(schedule_id)
    schedule.is_active = not schedule.is_active
    db.session.commit()
    flash(f'免疫规划已{"启用" if schedule.is_active else "禁用"}', 'success')
    return redirect(url_for('vaccinations.schedule_list'))

@bp.route('/reminders')
@login_required
def reminder_list():
    update_reminder_status()
    
    page = request.args.get('page', 1, type=int)
    per_page = current_app.config.get('PAGE_SIZE', 20)
    
    status = sanitize_search_query(request.args.get('status', ''))
    child_name = sanitize_search_query(request.args.get('child_name', ''))
    start_date = sanitize_search_query(request.args.get('start_date', ''))
    end_date = sanitize_search_query(request.args.get('end_date', ''))
    
    query = Reminder.query.join(Child).outerjoin(Vaccine)
    
    if status:
        query = query.filter_by(status=status)
    if child_name:
        query = query.filter(Child.name.like(f'%{child_name}%'))
    
    start_date_obj = parse_date_safe(start_date)
    if start_date_obj:
        query = query.filter(Reminder.due_date >= start_date_obj)
    
    end_date_obj = parse_date_safe(end_date)
    if end_date_obj:
        query = query.filter(Reminder.due_date <= end_date_obj)
    
    pagination = query.order_by(Reminder.due_date).paginate(
        page=page, per_page=per_page, error_out=False
    )
    reminders = pagination.items
    
    today = date.today()
    
    return render_template('vaccinations/reminder_list.html',
                          reminders=reminders,
                          pagination=pagination,
                          status=status,
                          child_name=child_name,
                          start_date=start_date,
                          end_date=end_date,
                          today=today)

@bp.route('/reminders/<int:reminder_id>/complete', methods=['POST'])
@login_required
def complete_reminder(reminder_id):
    reminder = Reminder.query.get_or_404(reminder_id)
    reminder.status = 'completed'
    db.session.commit()
    flash('提醒已标记为完成', 'success')
    return redirect(url_for('vaccinations.reminder_list'))

@bp.route('/reminders/<int:reminder_id>/cancel', methods=['POST'])
@login_required
def cancel_reminder(reminder_id):
    reminder = Reminder.query.get_or_404(reminder_id)
    reminder.status = 'cancelled'
    db.session.commit()
    flash('提醒已取消', 'success')
    return redirect(url_for('vaccinations.reminder_list'))

@bp.route('/reminders/refresh', methods=['POST'])
@login_required
def refresh_reminders():
    children = Child.query.filter_by(is_active=True).all()
    for child in children:
        generate_reminders_for_child(child)
    update_reminder_status()
    flash('提醒已刷新', 'success')
    return redirect(url_for('vaccinations.reminder_list'))

@bp.route('/child/<int:child_id>/certificate')
@login_required
def view_certificate(child_id):
    child = Child.query.get_or_404(child_id)
    
    records = VaccinationRecord.query.filter_by(
        child_id=child_id,
        is_valid=True
    ).order_by(VaccinationRecord.vaccination_date).all()
    
    pending_reminders = Reminder.query.filter_by(
        child_id=child_id
    ).filter(Reminder.status.in_(['pending', 'upcoming', 'overdue'])).order_by(
        Reminder.due_date
    ).all()
    
    community = Community.query.get(child.community_id) if child.community_id else None
    
    return render_template('vaccinations/certificate.html',
                          child=child,
                          records=records,
                          pending_reminders=pending_reminders,
                          community=community)

@bp.route('/child/<int:child_id>/certificate/pdf')
@login_required
def download_certificate(child_id):
    child = Child.query.get_or_404(child_id)
    
    records = VaccinationRecord.query.filter_by(
        child_id=child_id,
        is_valid=True
    ).order_by(VaccinationRecord.vaccination_date).all()
    
    pending_reminders = Reminder.query.filter_by(
        child_id=child_id
    ).filter(Reminder.status.in_(['pending', 'upcoming'])).order_by(
        Reminder.due_date
    ).all()
    
    community = Community.query.get(child.community_id) if child.community_id else None
    
    pdf_buffer = generate_vaccination_certificate_pdf(child, records, pending_reminders, community)
    
    response = make_response(pdf_buffer.getvalue())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename={child.name}_接种证_{datetime.now().strftime("%Y%m%d")}.pdf'
    
    return response

def get_vaccine_alternatives(vaccine_id):
    alternatives = VaccineAlternative.query.filter_by(
        original_vaccine_id=vaccine_id,
        is_active=True
    ).order_by(VaccineAlternative.priority).all()
    
    result = []
    for alt in alternatives:
        inventories = VaccineInventory.query.filter_by(
            vaccine_id=alt.alternative_vaccine_id
        ).all()
        
        available_clinics = []
        for inv in inventories:
            if inv.quantity > 0:
                available_clinics.append({
                    'clinic': inv.clinic,
                    'quantity': inv.quantity,
                    'batch_number': inv.batch_number,
                    'expiration_date': inv.expiration_date
                })
        
        result.append({
            'alternative': alt.alternative_vaccine,
            'priority': alt.priority,
            'available_clinics': available_clinics
        })
    
    return result

@bp.route('/vaccines/<int:vaccine_id>/alternatives')
@login_required
def vaccine_alternatives(vaccine_id):
    vaccine = Vaccine.query.get_or_404(vaccine_id)
    
    alternatives = get_vaccine_alternatives(vaccine_id)
    
    return render_template('vaccinations/alternatives.html',
                          vaccine=vaccine,
                          alternatives=alternatives)

def get_nearby_clinics_with_inventory(vaccine_id, latitude=None, longitude=None):
    inventories = VaccineInventory.query.filter_by(
        vaccine_id=vaccine_id
    ).filter(VaccineInventory.quantity > 0).all()
    
    result = []
    for inv in inventories:
        distance = None
        if latitude and longitude and inv.clinic.latitude and inv.clinic.longitude:
            distance = ((inv.clinic.latitude - latitude) ** 2 + 
                       (inv.clinic.longitude - longitude) ** 2) ** 0.5
        
        result.append({
            'clinic': inv.clinic,
            'inventory': inv,
            'distance': distance
        })
    
    if latitude and longitude:
        result.sort(key=lambda x: x['distance'] if x['distance'] else float('inf'))
    else:
        result.sort(key=lambda x: x['clinic'].name)
    
    return result

@bp.route('/vaccines/<int:vaccine_id>/nearby-clinics')
@login_required
def nearby_clinics(vaccine_id):
    vaccine = Vaccine.query.get_or_404(vaccine_id)
    
    clinics = get_nearby_clinics_with_inventory(vaccine_id)
    
    has_alternatives = VaccineAlternative.query.filter_by(
        original_vaccine_id=vaccine_id,
        is_active=True
    ).first() is not None
    
    return render_template('vaccinations/nearby_clinics.html',
                          vaccine=vaccine,
                          clinics=clinics,
                          has_alternatives=has_alternatives)
