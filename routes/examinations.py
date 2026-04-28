import io
import base64
from datetime import datetime, date
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required
from extensions import db
from models import Child, PhysicalExamination, MedicalStaff, GrowthStandard
from utils.security import sanitize_search_query, parse_date_safe, validate_date
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

bp = Blueprint('examinations', __name__, url_prefix='/examinations')

def calculate_age_months(birth_date, exam_date):
    return (exam_date.year - birth_date.year) * 12 + (exam_date.month - birth_date.month)

def evaluate_growth(value, standard):
    if not value or not standard:
        return None
    
    if standard.sd_minus_3 and value < standard.sd_minus_3:
        return '下'
    elif standard.sd_minus_2 and value < standard.sd_minus_2:
        return '中下'
    elif standard.sd_plus_2 and value > standard.sd_plus_2:
        return '中上'
    elif standard.sd_plus_3 and value > standard.sd_plus_3:
        return '上'
    else:
        return '中'

@bp.route('/')
@login_required
def list():
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    child_name = sanitize_search_query(request.args.get('child_name', ''))
    start_date = sanitize_search_query(request.args.get('start_date', ''))
    end_date = sanitize_search_query(request.args.get('end_date', ''))
    
    query = PhysicalExamination.query.join(Child)
    
    if child_name:
        query = query.filter(Child.name.like(f'%{child_name}%'))
    
    start_date_obj = parse_date_safe(start_date)
    if start_date_obj:
        query = query.filter(PhysicalExamination.exam_date >= start_date_obj)
    
    end_date_obj = parse_date_safe(end_date)
    if end_date_obj:
        query = query.filter(PhysicalExamination.exam_date <= end_date_obj)
    
    pagination = query.order_by(PhysicalExamination.exam_date.desc()).paginate(page=page, per_page=per_page, error_out=False)
    examinations = pagination.items
    
    return render_template('examinations/list.html',
                          examinations=examinations,
                          pagination=pagination,
                          child_name=child_name,
                          start_date=start_date,
                          end_date=end_date)

@bp.route('/child/<int:child_id>/add', methods=['GET', 'POST'])
@login_required
def add(child_id):
    child = Child.query.get_or_404(child_id)
    medical_staff = MedicalStaff.query.filter_by(is_active=True).all()
    
    today = date.today()
    age_months = calculate_age_months(child.birth_date, today)
    
    if request.method == 'POST':
        exam_date_str = request.form.get('exam_date', '')
        is_valid, result = validate_date(exam_date_str, allow_empty=False)
        if not is_valid:
            flash(result, 'danger')
            return render_template('examinations/form.html',
                                  child=child,
                                  medical_staff=medical_staff,
                                  exam=None)
        
        exam_date = result
        exam_age_months = calculate_age_months(child.birth_date, exam_date)
        
        weight = request.form.get('weight', type=float)
        height = request.form.get('height', type=float)
        head_circumference = request.form.get('head_circumference', type=float)
        chest_circumference = request.form.get('chest_circumference', type=float)
        arm_circumference = request.form.get('arm_circumference', type=float)
        
        standard_height = GrowthStandard.query.filter_by(
            age_type='月龄',
            age_months=exam_age_months,
            gender=child.gender,
            indicator='身高'
        ).first()
        
        standard_weight = GrowthStandard.query.filter_by(
            age_type='月龄',
            age_months=exam_age_months,
            gender=child.gender,
            indicator='体重'
        ).first()
        
        weight_evaluation = evaluate_growth(weight, standard_weight)
        height_evaluation = evaluate_growth(height, standard_height)
        
        bmi = None
        bmi_evaluation = None
        if height and weight and height > 0:
            height_m = height / 100
            bmi = round(weight / (height_m * height_m), 2)
            
            standard_bmi = GrowthStandard.query.filter_by(
                age_type='月龄',
                age_months=exam_age_months,
                gender=child.gender,
                indicator='BMI'
            ).first()
            bmi_evaluation = evaluate_growth(bmi, standard_bmi)
        
        hemoglobin = request.form.get('hemoglobin', type=float)
        hemoglobin_evaluation = None
        if hemoglobin:
            if hemoglobin < 110:
                hemoglobin_evaluation = '贫血'
            elif hemoglobin < 120:
                hemoglobin_evaluation = '轻度贫血'
            else:
                hemoglobin_evaluation = '正常'
        
        examiner_id = request.form.get('examiner_id', type=int)
        examiner = MedicalStaff.query.get(examiner_id) if examiner_id else None
        
        exam = PhysicalExamination(
            exam_date=exam_date,
            child_id=child.id,
            weight=weight,
            height=height,
            head_circumference=head_circumference,
            chest_circumference=chest_circumference,
            arm_circumference=arm_circumference,
            weight_evaluation=weight_evaluation,
            height_evaluation=height_evaluation,
            bmi=bmi,
            bmi_evaluation=bmi_evaluation,
            skin_color=request.form.get('skin_color', ''),
            lymph_nodes=request.form.get('lymph_nodes', ''),
            head_face=request.form.get('head_face', ''),
            eyes=request.form.get('eyes', ''),
            ears=request.form.get('ears', ''),
            nose=request.form.get('nose', ''),
            oral_cavity=request.form.get('oral_cavity', ''),
            neck=request.form.get('neck', ''),
            chest=request.form.get('chest', ''),
            lungs=request.form.get('lungs', ''),
            heart=request.form.get('heart', ''),
            abdomen=request.form.get('abdomen', ''),
            spine=request.form.get('spine', ''),
            limbs=request.form.get('limbs', ''),
            external_genitalia=request.form.get('external_genitalia', ''),
            neurological=request.form.get('neurological', ''),
            hemoglobin=hemoglobin,
            hemoglobin_evaluation=hemoglobin_evaluation,
            other_lab_tests=request.form.get('other_lab_tests', ''),
            nutritional_status=request.form.get('nutritional_status', ''),
            feeding_guidance=request.form.get('feeding_guidance', ''),
            disease_prevention=request.form.get('disease_prevention', ''),
            development_guidance=request.form.get('development_guidance', ''),
            referral_suggestion=request.form.get('referral_suggestion', ''),
            examiner_id=examiner_id,
            examiner_name=examiner.name if examiner else '',
            remarks=request.form.get('remarks', '')
        )
        
        db.session.add(exam)
        db.session.commit()
        flash('体检记录添加成功', 'success')
        return redirect(url_for('examinations.detail', exam_id=exam.id))
    
    return render_template('examinations/form.html',
                          child=child,
                          medical_staff=medical_staff,
                          exam=None,
                          today=today)

@bp.route('/<int:exam_id>')
@login_required
def detail(exam_id):
    exam = PhysicalExamination.query.get_or_404(exam_id)
    return render_template('examinations/detail.html', exam=exam)

@bp.route('/<int:exam_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(exam_id):
    exam = PhysicalExamination.query.get_or_404(exam_id)
    child = exam.child
    medical_staff = MedicalStaff.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        exam_date_str = request.form.get('exam_date', '')
        is_valid, result = validate_date(exam_date_str, allow_empty=False)
        if not is_valid:
            flash(result, 'danger')
            return render_template('examinations/form.html',
                                  child=child,
                                  medical_staff=medical_staff,
                                  exam=exam)
        
        exam.exam_date = result
        exam_age_months = calculate_age_months(child.birth_date, exam.exam_date)
        
        exam.weight = request.form.get('weight', type=float)
        exam.height = request.form.get('height', type=float)
        exam.head_circumference = request.form.get('head_circumference', type=float)
        exam.chest_circumference = request.form.get('chest_circumference', type=float)
        exam.arm_circumference = request.form.get('arm_circumference', type=float)
        
        standard_height = GrowthStandard.query.filter_by(
            age_type='月龄',
            age_months=exam_age_months,
            gender=child.gender,
            indicator='身高'
        ).first()
        
        standard_weight = GrowthStandard.query.filter_by(
            age_type='月龄',
            age_months=exam_age_months,
            gender=child.gender,
            indicator='体重'
        ).first()
        
        exam.weight_evaluation = evaluate_growth(exam.weight, standard_weight)
        exam.height_evaluation = evaluate_growth(exam.height, standard_height)
        
        if exam.height and exam.weight and exam.height > 0:
            height_m = exam.height / 100
            exam.bmi = round(exam.weight / (height_m * height_m), 2)
        else:
            exam.bmi = None
        exam.bmi_evaluation = None
        
        exam.hemoglobin = request.form.get('hemoglobin', type=float)
        if exam.hemoglobin:
            if exam.hemoglobin < 110:
                exam.hemoglobin_evaluation = '贫血'
            elif exam.hemoglobin < 120:
                exam.hemoglobin_evaluation = '轻度贫血'
            else:
                exam.hemoglobin_evaluation = '正常'
        else:
            exam.hemoglobin_evaluation = None
        
        examiner_id = request.form.get('examiner_id', type=int)
        examiner = MedicalStaff.query.get(examiner_id) if examiner_id else None
        exam.examiner_id = examiner_id
        exam.examiner_name = examiner.name if examiner else ''
        
        exam.skin_color = request.form.get('skin_color', '')
        exam.lymph_nodes = request.form.get('lymph_nodes', '')
        exam.head_face = request.form.get('head_face', '')
        exam.eyes = request.form.get('eyes', '')
        exam.ears = request.form.get('ears', '')
        exam.nose = request.form.get('nose', '')
        exam.oral_cavity = request.form.get('oral_cavity', '')
        exam.neck = request.form.get('neck', '')
        exam.chest = request.form.get('chest', '')
        exam.lungs = request.form.get('lungs', '')
        exam.heart = request.form.get('heart', '')
        exam.abdomen = request.form.get('abdomen', '')
        exam.spine = request.form.get('spine', '')
        exam.limbs = request.form.get('limbs', '')
        exam.external_genitalia = request.form.get('external_genitalia', '')
        exam.neurological = request.form.get('neurological', '')
        exam.other_lab_tests = request.form.get('other_lab_tests', '')
        exam.nutritional_status = request.form.get('nutritional_status', '')
        exam.feeding_guidance = request.form.get('feeding_guidance', '')
        exam.disease_prevention = request.form.get('disease_prevention', '')
        exam.development_guidance = request.form.get('development_guidance', '')
        exam.referral_suggestion = request.form.get('referral_suggestion', '')
        exam.remarks = request.form.get('remarks', '')
        
        db.session.commit()
        flash('体检记录更新成功', 'success')
        return redirect(url_for('examinations.detail', exam_id=exam.id))
    
    return render_template('examinations/form.html',
                          child=child,
                          medical_staff=medical_staff,
                          exam=exam)

@bp.route('/<int:exam_id>/delete', methods=['POST'])
@login_required
def delete(exam_id):
    exam = PhysicalExamination.query.get_or_404(exam_id)
    child_id = exam.child_id
    db.session.delete(exam)
    db.session.commit()
    flash('体检记录已删除', 'success')
    return redirect(url_for('children.detail', child_id=child_id))

@bp.route('/child/<int:child_id>/growth-chart')
@login_required
def growth_chart(child_id):
    child = Child.query.get_or_404(child_id)
    
    examinations = PhysicalExamination.query.filter_by(child_id=child_id).order_by(
        PhysicalExamination.exam_date
    ).all()
    
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    
    ax1 = axes[0, 0]
    ax1.set_title(f'{child.name} - 身高生长曲线', fontsize=14, fontweight='bold')
    ax1.set_xlabel('月龄')
    ax1.set_ylabel('身高 (cm)')
    ax1.grid(True, alpha=0.3)
    
    if examinations:
        ages = []
        heights = []
        for exam in examinations:
            age_months = calculate_age_months(child.birth_date, exam.exam_date)
            if exam.height:
                ages.append(age_months)
                heights.append(exam.height)
        
        if ages and heights:
            ax1.plot(ages, heights, 'o-', color='#1f77b4', linewidth=2, markersize=6, label='实测值')
            
            standards = GrowthStandard.query.filter_by(
                gender=child.gender,
                indicator='身高'
            ).order_by(GrowthStandard.age_months).all()
            
            if standards:
                std_ages = [s.age_months for s in standards]
                std_p3 = [s.p3 for s in standards if s.p3]
                std_p50 = [s.p50 for s in standards if s.p50]
                std_p97 = [s.p97 for s in standards if s.p97]
                
                valid_indices = [i for i, (p3, p50, p97) in enumerate(zip(std_p3, std_p50, std_p97)) if p3 and p50 and p97]
                if valid_indices:
                    plot_ages = [std_ages[i] for i in valid_indices]
                    plot_p3 = [std_p3[i] for i in valid_indices]
                    plot_p50 = [std_p50[i] for i in valid_indices]
                    plot_p97 = [std_p97[i] for i in valid_indices]
                    
                    ax1.plot(plot_ages, plot_p3, '--', color='#ff7f0e', linewidth=1.5, label='P3')
                    ax1.plot(plot_ages, plot_p50, '-', color='#2ca02c', linewidth=2, label='P50 (中位数)')
                    ax1.plot(plot_ages, plot_p97, '--', color='#d62728', linewidth=1.5, label='P97')
            
            ax1.legend()
    
    ax2 = axes[0, 1]
    ax2.set_title(f'{child.name} - 体重生长曲线', fontsize=14, fontweight='bold')
    ax2.set_xlabel('月龄')
    ax2.set_ylabel('体重 (kg)')
    ax2.grid(True, alpha=0.3)
    
    if examinations:
        ages = []
        weights = []
        for exam in examinations:
            age_months = calculate_age_months(child.birth_date, exam.exam_date)
            if exam.weight:
                ages.append(age_months)
                weights.append(exam.weight)
        
        if ages and weights:
            ax2.plot(ages, weights, 'o-', color='#9467bd', linewidth=2, markersize=6, label='实测值')
            
            standards = GrowthStandard.query.filter_by(
                gender=child.gender,
                indicator='体重'
            ).order_by(GrowthStandard.age_months).all()
            
            if standards:
                std_ages = [s.age_months for s in standards]
                std_p3 = [s.p3 for s in standards if s.p3]
                std_p50 = [s.p50 for s in standards if s.p50]
                std_p97 = [s.p97 for s in standards if s.p97]
                
                valid_indices = [i for i, (p3, p50, p97) in enumerate(zip(std_p3, std_p50, std_p97)) if p3 and p50 and p97]
                if valid_indices:
                    plot_ages = [std_ages[i] for i in valid_indices]
                    plot_p3 = [std_p3[i] for i in valid_indices]
                    plot_p50 = [std_p50[i] for i in valid_indices]
                    plot_p97 = [std_p97[i] for i in valid_indices]
                    
                    ax2.plot(plot_ages, plot_p3, '--', color='#ff7f0e', linewidth=1.5, label='P3')
                    ax2.plot(plot_ages, plot_p50, '-', color='#2ca02c', linewidth=2, label='P50 (中位数)')
                    ax2.plot(plot_ages, plot_p97, '--', color='#d62728', linewidth=1.5, label='P97')
            
            ax2.legend()
    
    ax3 = axes[1, 0]
    ax3.set_title(f'{child.name} - BMI变化趋势', fontsize=14, fontweight='bold')
    ax3.set_xlabel('月龄')
    ax3.set_ylabel('BMI')
    ax3.grid(True, alpha=0.3)
    
    if examinations:
        ages = []
        bmis = []
        for exam in examinations:
            age_months = calculate_age_months(child.birth_date, exam.exam_date)
            if exam.bmi:
                ages.append(age_months)
                bmis.append(exam.bmi)
        
        if ages and bmis:
            ax3.plot(ages, bmis, 'o-', color='#e377c2', linewidth=2, markersize=6)
    
    ax4 = axes[1, 1]
    ax4.set_title(f'{child.name} - 头围生长曲线', fontsize=14, fontweight='bold')
    ax4.set_xlabel('月龄')
    ax4.set_ylabel('头围 (cm)')
    ax4.grid(True, alpha=0.3)
    
    if examinations:
        ages = []
        head_circs = []
        for exam in examinations:
            age_months = calculate_age_months(child.birth_date, exam.exam_date)
            if exam.head_circumference:
                ages.append(age_months)
                head_circs.append(exam.head_circumference)
        
        if ages and head_circs:
            ax4.plot(ages, head_circs, 'o-', color='#17becf', linewidth=2, markersize=6)
    
    plt.tight_layout()
    
    img = io.BytesIO()
    plt.savefig(img, format='png', dpi=100, bbox_inches='tight')
    img.seek(0)
    plt.close()
    
    chart_url = base64.b64encode(img.getvalue()).decode()
    
    return render_template('examinations/growth_chart.html',
                          child=child,
                          examinations=examinations,
                          chart_url=chart_url)
