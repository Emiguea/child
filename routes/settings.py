from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from werkzeug.security import generate_password_hash
from extensions import db
from models import Community, MedicalStaff, GrowthStandard, User, Child, PhysicalExamination

bp = Blueprint('settings', __name__, url_prefix='/settings')

@bp.route('/')
@login_required
def index():
    return render_template('settings/index.html')

@bp.route('/communities')
@login_required
def communities():
    communities = Community.query.order_by(Community.created_at.desc()).all()
    return render_template('settings/communities.html', communities=communities)

@bp.route('/communities/add', methods=['GET', 'POST'])
@login_required
def add_community():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if not name:
            flash('请输入社区名称', 'danger')
            return render_template('settings/community_form.html', community=None)
        
        community = Community(
            name=name,
            address=request.form.get('address', ''),
            contact_person=request.form.get('contact_person', ''),
            contact_phone=request.form.get('contact_phone', ''),
            description=request.form.get('description', '')
        )
        db.session.add(community)
        db.session.commit()
        flash('社区添加成功', 'success')
        return redirect(url_for('settings.communities'))
    
    return render_template('settings/community_form.html', community=None)

@bp.route('/communities/<int:community_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_community(community_id):
    community = Community.query.get_or_404(community_id)
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if not name:
            flash('请输入社区名称', 'danger')
            return render_template('settings/community_form.html', community=community)
        
        community.name = name
        community.address = request.form.get('address', '')
        community.contact_person = request.form.get('contact_person', '')
        community.contact_phone = request.form.get('contact_phone', '')
        community.description = request.form.get('description', '')
        community.is_active = request.form.get('is_active') == 'on'
        
        db.session.commit()
        flash('社区更新成功', 'success')
        return redirect(url_for('settings.communities'))
    
    return render_template('settings/community_form.html', community=community)

@bp.route('/communities/<int:community_id>/delete', methods=['POST'])
@login_required
def delete_community(community_id):
    community = Community.query.get_or_404(community_id)
    
    child_count = Child.query.filter_by(community_id=community_id).count()
    staff_count = MedicalStaff.query.filter_by(community_id=community_id).count()
    
    if child_count > 0 or staff_count > 0:
        flash('该社区下还有关联的儿童或医务人员，无法删除', 'danger')
        return redirect(url_for('settings.communities'))
    
    db.session.delete(community)
    db.session.commit()
    flash('社区删除成功', 'success')
    return redirect(url_for('settings.communities'))

@bp.route('/medical-staff')
@login_required
def medical_staff():
    staff_list = MedicalStaff.query.order_by(MedicalStaff.created_at.desc()).all()
    return render_template('settings/medical_staff.html', staff_list=staff_list)

@bp.route('/medical-staff/add', methods=['GET', 'POST'])
@login_required
def add_medical_staff():
    communities = Community.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if not name:
            flash('请输入姓名', 'danger')
            return render_template('settings/medical_staff_form.html', 
                                  staff=None, 
                                  communities=communities)
        
        staff_no = request.form.get('staff_no', '').strip()
        if staff_no:
            existing = MedicalStaff.query.filter_by(staff_no=staff_no).first()
            if existing:
                flash('该工号已存在', 'danger')
                return render_template('settings/medical_staff_form.html',
                                      staff=None,
                                      communities=communities)
        
        staff = MedicalStaff(
            staff_no=staff_no if staff_no else None,
            name=name,
            gender=request.form.get('gender', ''),
            title=request.form.get('title', ''),
            department=request.form.get('department', ''),
            phone=request.form.get('phone', ''),
            community_id=request.form.get('community_id', type=int)
        )
        db.session.add(staff)
        db.session.commit()
        flash('医务人员添加成功', 'success')
        return redirect(url_for('settings.medical_staff'))
    
    return render_template('settings/medical_staff_form.html',
                          staff=None,
                          communities=communities)

@bp.route('/medical-staff/<int:staff_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_medical_staff(staff_id):
    staff = MedicalStaff.query.get_or_404(staff_id)
    communities = Community.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if not name:
            flash('请输入姓名', 'danger')
            return render_template('settings/medical_staff_form.html',
                                  staff=staff,
                                  communities=communities)
        
        staff_no = request.form.get('staff_no', '').strip()
        if staff_no and staff_no != staff.staff_no:
            existing = MedicalStaff.query.filter_by(staff_no=staff_no).first()
            if existing:
                flash('该工号已存在', 'danger')
                return render_template('settings/medical_staff_form.html',
                                      staff=staff,
                                      communities=communities)
        
        staff.staff_no = staff_no if staff_no else None
        staff.name = name
        staff.gender = request.form.get('gender', '')
        staff.title = request.form.get('title', '')
        staff.department = request.form.get('department', '')
        staff.phone = request.form.get('phone', '')
        staff.community_id = request.form.get('community_id', type=int)
        staff.is_active = request.form.get('is_active') == 'on'
        
        db.session.commit()
        flash('医务人员更新成功', 'success')
        return redirect(url_for('settings.medical_staff'))
    
    return render_template('settings/medical_staff_form.html',
                          staff=staff,
                          communities=communities)

@bp.route('/medical-staff/<int:staff_id>/delete', methods=['POST'])
@login_required
def delete_medical_staff(staff_id):
    staff = MedicalStaff.query.get_or_404(staff_id)
    
    exam_count = PhysicalExamination.query.filter_by(examiner_id=staff_id).count()
    if exam_count > 0:
        flash('该医务人员还有关联的体检记录，无法删除', 'danger')
        return redirect(url_for('settings.medical_staff'))
    
    db.session.delete(staff)
    db.session.commit()
    flash('医务人员删除成功', 'success')
    return redirect(url_for('settings.medical_staff'))

@bp.route('/growth-standards')
@login_required
def growth_standards():
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    gender = request.args.get('gender', '')
    indicator = request.args.get('indicator', '')
    
    query = GrowthStandard.query
    
    if gender:
        query = query.filter_by(gender=gender)
    if indicator:
        query = query.filter_by(indicator=indicator)
    
    pagination = query.order_by(
        GrowthStandard.age_months,
        GrowthStandard.gender,
        GrowthStandard.indicator
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    standards = pagination.items
    
    indicators = db.session.query(GrowthStandard.indicator).distinct().all()
    indicators = [i[0] for i in indicators]
    
    return render_template('settings/growth_standards.html',
                          standards=standards,
                          pagination=pagination,
                          gender=gender,
                          indicator=indicator,
                          indicators=indicators)

@bp.route('/growth-standards/<int:standard_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_growth_standard(standard_id):
    standard = GrowthStandard.query.get_or_404(standard_id)
    
    if request.method == 'POST':
        standard.p3 = request.form.get('p3', type=float)
        standard.p10 = request.form.get('p10', type=float)
        standard.p25 = request.form.get('p25', type=float)
        standard.p50 = request.form.get('p50', type=float)
        standard.p75 = request.form.get('p75', type=float)
        standard.p90 = request.form.get('p90', type=float)
        standard.p97 = request.form.get('p97', type=float)
        standard.sd_minus_3 = request.form.get('sd_minus_3', type=float)
        standard.sd_minus_2 = request.form.get('sd_minus_2', type=float)
        standard.sd_minus_1 = request.form.get('sd_minus_1', type=float)
        standard.sd_0 = request.form.get('sd_0', type=float)
        standard.sd_plus_1 = request.form.get('sd_plus_1', type=float)
        standard.sd_plus_2 = request.form.get('sd_plus_2', type=float)
        standard.sd_plus_3 = request.form.get('sd_plus_3', type=float)
        
        db.session.commit()
        flash('生长标准更新成功', 'success')
        return redirect(url_for('settings.growth_standards'))
    
    return render_template('settings/growth_standard_form.html', standard=standard)

@bp.route('/users')
@login_required
def users():
    if current_user.role != 'admin':
        flash('只有管理员可以访问用户管理', 'danger')
        return redirect(url_for('index'))
    
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('settings/users.html', users=users)

@bp.route('/users/add', methods=['GET', 'POST'])
@login_required
def add_user():
    if current_user.role != 'admin':
        flash('只有管理员可以添加用户', 'danger')
        return redirect(url_for('index'))
    
    communities = Community.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        password_confirm = request.form.get('password_confirm', '')
        
        if not username or not password:
            flash('请填写用户名和密码', 'danger')
            return render_template('settings/user_form.html',
                                  user=None,
                                  communities=communities)
        
        if password != password_confirm:
            flash('两次输入的密码不一致', 'danger')
            return render_template('settings/user_form.html',
                                  user=None,
                                  communities=communities)
        
        existing = User.query.filter_by(username=username).first()
        if existing:
            flash('该用户名已存在', 'danger')
            return render_template('settings/user_form.html',
                                  user=None,
                                  communities=communities)
        
        user = User(
            username=username,
            real_name=request.form.get('real_name', ''),
            role=request.form.get('role', 'staff'),
            community_id=request.form.get('community_id', type=int)
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        flash('用户添加成功', 'success')
        return redirect(url_for('settings.users'))
    
    return render_template('settings/user_form.html',
                          user=None,
                          communities=communities)

@bp.route('/users/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_user(user_id):
    if current_user.role != 'admin' and current_user.id != user_id:
        flash('无权编辑此用户', 'danger')
        return redirect(url_for('index'))
    
    user = User.query.get_or_404(user_id)
    communities = Community.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        real_name = request.form.get('real_name', '')
        password = request.form.get('password', '')
        
        if current_user.role == 'admin':
            user.role = request.form.get('role', 'staff')
            user.community_id = request.form.get('community_id', type=int)
            user.is_active = request.form.get('is_active') == 'on'
        
        user.real_name = real_name
        
        if password:
            password_confirm = request.form.get('password_confirm', '')
            if password != password_confirm:
                flash('两次输入的密码不一致', 'danger')
                return render_template('settings/user_form.html',
                                      user=user,
                                      communities=communities)
            user.set_password(password)
        
        db.session.commit()
        flash('用户信息更新成功', 'success')
        
        if current_user.role == 'admin':
            return redirect(url_for('settings.users'))
        else:
            return redirect(url_for('index'))
    
    return render_template('settings/user_form.html',
                          user=user,
                          communities=communities)

@bp.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
def delete_user(user_id):
    if current_user.role != 'admin':
        flash('只有管理员可以删除用户', 'danger')
        return redirect(url_for('index'))
    
    if current_user.id == user_id:
        flash('不能删除自己的账户', 'danger')
        return redirect(url_for('settings.users'))
    
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    flash('用户删除成功', 'success')
    return redirect(url_for('settings.users'))


