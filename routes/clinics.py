from datetime import datetime, date
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, make_response
from flask_login import login_required
from extensions import db
from models import (VaccinationClinic, VaccineInventory, Vaccine, VaccineAlternative,
                    Child, VaccinationRecord, Reminder, Community)
from utils.security import sanitize_search_query, sanitize_input, validate_text, parse_date_safe, validate_date

bp = Blueprint('clinics', __name__, url_prefix='/clinics')

@bp.route('/')
@login_required
def list():
    page = request.args.get('page', 1, type=int)
    per_page = current_app.config.get('PAGE_SIZE', 20)
    
    name = sanitize_search_query(request.args.get('name', ''))
    
    query = VaccinationClinic.query
    
    if name:
        query = query.filter(VaccinationClinic.name.like(f'%{name}%'))
    
    pagination = query.order_by(VaccinationClinic.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    clinics = pagination.items
    
    return render_template('clinics/list.html',
                          clinics=clinics,
                          pagination=pagination,
                          name=name)

@bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        code = request.form.get('code', '').strip()
        address = request.form.get('address', '').strip()
        contact_person = request.form.get('contact_person', '').strip()
        contact_phone = request.form.get('contact_phone', '').strip()
        latitude = request.form.get('latitude', type=float)
        longitude = request.form.get('longitude', type=float)
        working_hours = request.form.get('working_hours', '').strip()
        description = request.form.get('description', '').strip()
        
        if not name:
            flash('请填写门诊名称', 'danger')
            return render_template('clinics/form.html', clinic=None)
        
        if code:
            existing = VaccinationClinic.query.filter_by(code=code).first()
            if existing:
                flash('门诊编码已存在', 'danger')
                return render_template('clinics/form.html', clinic=None)
        
        clinic = VaccinationClinic(
            name=name,
            code=code if code else None,
            address=address,
            contact_person=contact_person,
            contact_phone=contact_phone,
            latitude=latitude,
            longitude=longitude,
            working_hours=working_hours,
            description=description
        )
        
        db.session.add(clinic)
        db.session.commit()
        flash('接种门诊添加成功', 'success')
        return redirect(url_for('clinics.list'))
    
    return render_template('clinics/form.html', clinic=None)

@bp.route('/<int:clinic_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(clinic_id):
    clinic = VaccinationClinic.query.get_or_404(clinic_id)
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        code = request.form.get('code', '').strip()
        address = request.form.get('address', '').strip()
        contact_person = request.form.get('contact_person', '').strip()
        contact_phone = request.form.get('contact_phone', '').strip()
        latitude = request.form.get('latitude', type=float)
        longitude = request.form.get('longitude', type=float)
        working_hours = request.form.get('working_hours', '').strip()
        description = request.form.get('description', '').strip()
        
        if not name:
            flash('请填写门诊名称', 'danger')
            return render_template('clinics/form.html', clinic=clinic)
        
        if code and code != clinic.code:
            existing = VaccinationClinic.query.filter_by(code=code).first()
            if existing and existing.id != clinic.id:
                flash('门诊编码已存在', 'danger')
                return render_template('clinics/form.html', clinic=clinic)
        
        clinic.name = name
        clinic.code = code if code else None
        clinic.address = address
        clinic.contact_person = contact_person
        clinic.contact_phone = contact_phone
        clinic.latitude = latitude
        clinic.longitude = longitude
        clinic.working_hours = working_hours
        clinic.description = description
        
        db.session.commit()
        flash('接种门诊更新成功', 'success')
        return redirect(url_for('clinics.list'))
    
    return render_template('clinics/form.html', clinic=clinic)

@bp.route('/<int:clinic_id>/toggle', methods=['POST'])
@login_required
def toggle(clinic_id):
    clinic = VaccinationClinic.query.get_or_404(clinic_id)
    clinic.is_active = not clinic.is_active
    db.session.commit()
    flash(f'接种门诊已{"启用" if clinic.is_active else "禁用"}', 'success')
    return redirect(url_for('clinics.list'))

@bp.route('/<int:clinic_id>/inventory')
@login_required
def inventory(clinic_id):
    clinic = VaccinationClinic.query.get_or_404(clinic_id)
    
    inventory_items = VaccineInventory.query.filter_by(
        clinic_id=clinic_id
    ).join(Vaccine).order_by(Vaccine.name).all()
    
    vaccine_map = {}
    for item in inventory_items:
        vaccine_map[item.vaccine_id] = item
    
    return render_template('clinics/inventory.html',
                          clinic=clinic,
                          inventory_items=inventory_items)

@bp.route('/<int:clinic_id>/inventory/add', methods=['GET', 'POST'])
@login_required
def add_inventory(clinic_id):
    clinic = VaccinationClinic.query.get_or_404(clinic_id)
    vaccines = Vaccine.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        vaccine_id = request.form.get('vaccine_id', type=int)
        batch_number = request.form.get('batch_number', '').strip()
        quantity = request.form.get('quantity', type=int, default=0)
        min_stock = request.form.get('min_stock', type=int, default=10)
        expiration_date_str = request.form.get('expiration_date', '')
        
        if not vaccine_id:
            flash('请选择疫苗', 'danger')
            return render_template('clinics/inventory_form.html',
                                  clinic=clinic,
                                  vaccines=vaccines,
                                  inventory=None)
        
        existing = VaccineInventory.query.filter_by(
            clinic_id=clinic_id,
            vaccine_id=vaccine_id
        ).first()
        
        if existing:
            flash('该疫苗在本门诊已有库存记录，请编辑现有记录', 'danger')
            return render_template('clinics/inventory_form.html',
                                  clinic=clinic,
                                  vaccines=vaccines,
                                  inventory=None)
        
        expiration_date = None
        if expiration_date_str:
            is_valid, result = validate_date(expiration_date_str, allow_empty=True)
            if not is_valid:
                flash(result, 'danger')
                return render_template('clinics/inventory_form.html',
                                      clinic=clinic,
                                      vaccines=vaccines,
                                      inventory=None)
            expiration_date = result
        
        inventory = VaccineInventory(
            clinic_id=clinic_id,
            vaccine_id=vaccine_id,
            batch_number=batch_number,
            quantity=quantity,
            min_stock=min_stock,
            expiration_date=expiration_date,
            status='available' if quantity > 0 else 'out_of_stock'
        )
        
        db.session.add(inventory)
        db.session.commit()
        flash('库存添加成功', 'success')
        return redirect(url_for('clinics.inventory', clinic_id=clinic_id))
    
    return render_template('clinics/inventory_form.html',
                          clinic=clinic,
                          vaccines=vaccines,
                          inventory=None)

@bp.route('/inventory/<int:inventory_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_inventory(inventory_id):
    inventory = VaccineInventory.query.get_or_404(inventory_id)
    clinic = inventory.clinic
    vaccines = Vaccine.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        vaccine_id = request.form.get('vaccine_id', type=int)
        batch_number = request.form.get('batch_number', '').strip()
        quantity = request.form.get('quantity', type=int, default=0)
        min_stock = request.form.get('min_stock', type=int, default=10)
        expiration_date_str = request.form.get('expiration_date', '')
        
        if not vaccine_id:
            flash('请选择疫苗', 'danger')
            return render_template('clinics/inventory_form.html',
                                  clinic=clinic,
                                  vaccines=vaccines,
                                  inventory=inventory)
        
        existing = VaccineInventory.query.filter_by(
            clinic_id=inventory.clinic_id,
            vaccine_id=vaccine_id
        ).first()
        
        if existing and existing.id != inventory.id:
            flash('该疫苗在本门诊已有库存记录', 'danger')
            return render_template('clinics/inventory_form.html',
                                  clinic=clinic,
                                  vaccines=vaccines,
                                  inventory=inventory)
        
        expiration_date = inventory.expiration_date
        if expiration_date_str:
            is_valid, result = validate_date(expiration_date_str, allow_empty=True)
            if not is_valid:
                flash(result, 'danger')
                return render_template('clinics/inventory_form.html',
                                      clinic=clinic,
                                      vaccines=vaccines,
                                      inventory=inventory)
            expiration_date = result
        
        inventory.vaccine_id = vaccine_id
        inventory.batch_number = batch_number
        inventory.quantity = quantity
        inventory.min_stock = min_stock
        inventory.expiration_date = expiration_date
        inventory.status = 'available' if quantity > 0 else 'out_of_stock'
        
        db.session.commit()
        flash('库存更新成功', 'success')
        return redirect(url_for('clinics.inventory', clinic_id=inventory.clinic_id))
    
    return render_template('clinics/inventory_form.html',
                          clinic=clinic,
                          vaccines=vaccines,
                          inventory=inventory)

def get_vaccine_alternatives(vaccine_id):
    alternatives = VaccineAlternative.query.filter_by(
        original_vaccine_id=vaccine_id,
        is_active=True
    ).order_by(VaccineAlternative.priority).all()
    
    result = []
    for alt in alternatives:
        inventories = VaccineInventory.query.filter_by(
            vaccine_id=alt.alternative_vaccine_id,
            status='available'
        ).all()
        
        available_clinics = []
        for inv in inventories:
            if inv.quantity > 0:
                available_clinics.append({
                    'clinic': inv.clinic,
                    'quantity': inv.quantity,
                    'batch_number': inv.batch_number
                })
        
        result.append({
            'alternative': alt.alternative_vaccine,
            'priority': alt.priority,
            'available_clinics': available_clinics
        })
    
    return result

def get_nearby_clinics_with_inventory(vaccine_id, latitude=None, longitude=None, limit=5):
    inventories = VaccineInventory.query.filter_by(
        vaccine_id=vaccine_id,
        status='available'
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
    
    return result[:limit]
