import io
import base64
from datetime import datetime, date, timedelta
from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required
from sqlalchemy import func
from extensions import db
from models import Child, PhysicalExamination, Community
from utils.security import sanitize_search_query
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

bp = Blueprint('statistics', __name__, url_prefix='/statistics')

@bp.route('/')
@login_required
def index():
    today = date.today()
    first_day = date(today.year, 1, 1)
    
    start_date = sanitize_search_query(request.args.get('start_date', first_day.strftime('%Y-%m-%d')))
    end_date = sanitize_search_query(request.args.get('end_date', today.strftime('%Y-%m-%d')))
    
    try:
        start = datetime.strptime(start_date, '%Y-%m-%d').date()
        end = datetime.strptime(end_date, '%Y-%m-%d').date()
    except ValueError:
        start = first_day
        end = today
    
    total_children = Child.query.filter_by(is_active=True).count()
    
    exam_count = PhysicalExamination.query.filter(
        PhysicalExamination.exam_date >= start,
        PhysicalExamination.exam_date <= end
    ).count()
    
    avg_height = db.session.query(func.avg(PhysicalExamination.height)).filter(
        PhysicalExamination.exam_date >= start,
        PhysicalExamination.exam_date <= end,
        PhysicalExamination.height.isnot(None)
    ).scalar()
    
    avg_weight = db.session.query(func.avg(PhysicalExamination.weight)).filter(
        PhysicalExamination.exam_date >= start,
        PhysicalExamination.exam_date <= end,
        PhysicalExamination.weight.isnot(None)
    ).scalar()
    
    underweight_count = PhysicalExamination.query.filter(
        PhysicalExamination.exam_date >= start,
        PhysicalExamination.exam_date <= end,
        PhysicalExamination.weight_evaluation == '中下'
    ).count()
    
    overweight_count = PhysicalExamination.query.filter(
        PhysicalExamination.exam_date >= start,
        PhysicalExamination.exam_date <= end,
        PhysicalExamination.weight_evaluation == '中上'
    ).count()
    
    anemia_count = PhysicalExamination.query.filter(
        PhysicalExamination.exam_date >= start,
        PhysicalExamination.exam_date <= end,
        PhysicalExamination.hemoglobin_evaluation.in_(['贫血', '轻度贫血'])
    ).count()
    
    communities = Community.query.filter_by(is_active=True).all()
    community_stats = []
    for comm in communities:
        comm_children = Child.query.filter_by(
            community_id=comm.id,
            is_active=True
        ).count()
        comm_exams = PhysicalExamination.query.join(Child).filter(
            Child.community_id == comm.id,
            PhysicalExamination.exam_date >= start,
            PhysicalExamination.exam_date <= end
        ).count()
        community_stats.append({
            'name': comm.name,
            'children_count': comm_children,
            'exams_count': comm_exams
        })
    
    male_count = Child.query.filter_by(gender='男', is_active=True).count()
    female_count = Child.query.filter_by(gender='女', is_active=True).count()
    
    age_groups = {
        '0-1岁': 0,
        '1-3岁': 0,
        '3-6岁': 0,
        '6岁以上': 0
    }
    
    children = Child.query.filter_by(is_active=True).all()
    for child in children:
        age_months = (today.year - child.birth_date.year) * 12 + (today.month - child.birth_date.month)
        if age_months < 12:
            age_groups['0-1岁'] += 1
        elif age_months < 36:
            age_groups['1-3岁'] += 1
        elif age_months < 72:
            age_groups['3-6岁'] += 1
        else:
            age_groups['6岁以上'] += 1
    
    return render_template('statistics/index.html',
                          start_date=start_date,
                          end_date=end_date,
                          total_children=total_children,
                          exam_count=exam_count,
                          avg_height=round(avg_height, 1) if avg_height else None,
                          avg_weight=round(avg_weight, 2) if avg_weight else None,
                          underweight_count=underweight_count,
                          overweight_count=overweight_count,
                          anemia_count=anemia_count,
                          community_stats=community_stats,
                          male_count=male_count,
                          female_count=female_count,
                          age_groups=age_groups)

@bp.route('/gender-chart')
@login_required
def gender_chart():
    male_count = Child.query.filter_by(gender='男', is_active=True).count()
    female_count = Child.query.filter_by(gender='女', is_active=True).count()
    
    fig, ax = plt.subplots(figsize=(8, 6))
    
    labels = ['男', '女']
    sizes = [male_count, female_count]
    colors = ['#1f77b4', '#ff7f0e']
    
    ax.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%',
           shadow=True, startangle=90)
    ax.set_title('儿童性别分布', fontsize=14, fontweight='bold')
    ax.axis('equal')
    
    img = io.BytesIO()
    plt.savefig(img, format='png', dpi=100, bbox_inches='tight')
    img.seek(0)
    plt.close()
    
    return base64.b64encode(img.getvalue()).decode()

@bp.route('/age-chart')
@login_required
def age_chart():
    today = date.today()
    age_groups = {
        '0-1岁': 0,
        '1-3岁': 0,
        '3-6岁': 0,
        '6岁以上': 0
    }
    
    children = Child.query.filter_by(is_active=True).all()
    for child in children:
        age_months = (today.year - child.birth_date.year) * 12 + (today.month - child.birth_date.month)
        if age_months < 12:
            age_groups['0-1岁'] += 1
        elif age_months < 36:
            age_groups['1-3岁'] += 1
        elif age_months < 72:
            age_groups['3-6岁'] += 1
        else:
            age_groups['6岁以上'] += 1
    
    fig, ax = plt.subplots(figsize=(10, 6))
    
    labels = list(age_groups.keys())
    counts = list(age_groups.values())
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728']
    
    bars = ax.bar(labels, counts, color=colors, alpha=0.7)
    
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{int(height)}人',
                ha='center', va='bottom')
    
    ax.set_title('儿童年龄分布', fontsize=14, fontweight='bold')
    ax.set_ylabel('人数')
    ax.set_xlabel('年龄段')
    ax.grid(axis='y', alpha=0.3)
    
    img = io.BytesIO()
    plt.savefig(img, format='png', dpi=100, bbox_inches='tight')
    img.seek(0)
    plt.close()
    
    return base64.b64encode(img.getvalue()).decode()

@bp.route('/monthly-exams-chart')
@login_required
def monthly_exams_chart():
    today = date.today()
    year = today.year
    
    monthly_counts = {}
    for month in range(1, 13):
        monthly_counts[month] = 0
    
    exams = PhysicalExamination.query.filter(
        func.strftime('%Y', PhysicalExamination.exam_date) == str(year)
    ).all()
    
    for exam in exams:
        month = exam.exam_date.month
        monthly_counts[month] += 1
    
    fig, ax = plt.subplots(figsize=(12, 6))
    
    months = ['1月', '2月', '3月', '4月', '5月', '6月', 
              '7月', '8月', '9月', '10月', '11月', '12月']
    counts = [monthly_counts[m] for m in range(1, 13)]
    
    ax.plot(months, counts, 'o-', color='#1f77b4', linewidth=2, markersize=8)
    ax.fill_between(months, counts, alpha=0.3, color='#1f77b4')
    
    ax.set_title(f'{year}年月度体检次数', fontsize=14, fontweight='bold')
    ax.set_ylabel('体检次数')
    ax.set_xlabel('月份')
    ax.grid(alpha=0.3)
    
    for i, count in enumerate(counts):
        ax.text(i, count, str(count), ha='center', va='bottom')
    
    img = io.BytesIO()
    plt.savefig(img, format='png', dpi=100, bbox_inches='tight')
    img.seek(0)
    plt.close()
    
    return base64.b64encode(img.getvalue()).decode()

@bp.route('/nutrition-chart')
@login_required
def nutrition_chart():
    today = date.today()
    first_day = date(today.year, 1, 1)
    
    evaluations = db.session.query(
        PhysicalExamination.weight_evaluation,
        func.count(PhysicalExamination.id)
    ).filter(
        PhysicalExamination.exam_date >= first_day,
        PhysicalExamination.exam_date <= today,
        PhysicalExamination.weight_evaluation.isnot(None)
    ).group_by(PhysicalExamination.weight_evaluation).all()
    
    eval_dict = {'下': 0, '中下': 0, '中': 0, '中上': 0, '上': 0}
    for eval_type, count in evaluations:
        if eval_type in eval_dict:
            eval_dict[eval_type] = count
    
    fig, ax = plt.subplots(figsize=(10, 6))
    
    labels = list(eval_dict.keys())
    counts = list(eval_dict.values())
    colors = ['#d62728', '#ff7f0e', '#2ca02c', '#1f77b4', '#9467bd']
    
    bars = ax.bar(labels, counts, color=colors, alpha=0.7)
    
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{int(height)}人',
                ha='center', va='bottom')
    
    ax.set_title(f'{today.year}年体重评价分布', fontsize=14, fontweight='bold')
    ax.set_ylabel('人数')
    ax.set_xlabel('评价等级')
    ax.grid(axis='y', alpha=0.3)
    
    img = io.BytesIO()
    plt.savefig(img, format='png', dpi=100, bbox_inches='tight')
    img.seek(0)
    plt.close()
    
    return base64.b64encode(img.getvalue()).decode()

@bp.route('/report')
@login_required
def report():
    today = date.today()
    first_day = date(today.year, 1, 1)
    
    start_date = sanitize_search_query(request.args.get('start_date', first_day.strftime('%Y-%m-%d')))
    end_date = sanitize_search_query(request.args.get('end_date', today.strftime('%Y-%m-%d')))
    
    try:
        start = datetime.strptime(start_date, '%Y-%m-%d').date()
        end = datetime.strptime(end_date, '%Y-%m-%d').date()
    except ValueError:
        start = first_day
        end = today
    
    exam_count = PhysicalExamination.query.filter(
        PhysicalExamination.exam_date >= start,
        PhysicalExamination.exam_date <= end
    ).count()
    
    unique_children = db.session.query(PhysicalExamination.child_id).filter(
        PhysicalExamination.exam_date >= start,
        PhysicalExamination.exam_date <= end
    ).distinct().count()
    
    evaluations = db.session.query(
        PhysicalExamination.weight_evaluation,
        func.count(PhysicalExamination.id)
    ).filter(
        PhysicalExamination.exam_date >= start,
        PhysicalExamination.exam_date <= end,
        PhysicalExamination.weight_evaluation.isnot(None)
    ).group_by(PhysicalExamination.weight_evaluation).all()
    
    eval_summary = {}
    for eval_type, count in evaluations:
        eval_summary[eval_type] = count
    
    hemoglobin_stats = db.session.query(
        PhysicalExamination.hemoglobin_evaluation,
        func.count(PhysicalExamination.id)
    ).filter(
        PhysicalExamination.exam_date >= start,
        PhysicalExamination.exam_date <= end,
        PhysicalExamination.hemoglobin_evaluation.isnot(None)
    ).group_by(PhysicalExamination.hemoglobin_evaluation).all()
    
    hemoglobin_summary = {}
    for eval_type, count in hemoglobin_stats:
        hemoglobin_summary[eval_type] = count
    
    avg_height = db.session.query(func.avg(PhysicalExamination.height)).filter(
        PhysicalExamination.exam_date >= start,
        PhysicalExamination.exam_date <= end,
        PhysicalExamination.height.isnot(None)
    ).scalar()
    
    avg_weight = db.session.query(func.avg(PhysicalExamination.weight)).filter(
        PhysicalExamination.exam_date >= start,
        PhysicalExamination.exam_date <= end,
        PhysicalExamination.weight.isnot(None)
    ).scalar()
    
    communities = Community.query.filter_by(is_active=True).all()
    community_reports = []
    for comm in communities:
        comm_exams = PhysicalExamination.query.join(Child).filter(
            Child.community_id == comm.id,
            PhysicalExamination.exam_date >= start,
            PhysicalExamination.exam_date <= end
        ).count()
        
        comm_children = db.session.query(PhysicalExamination.child_id).join(Child).filter(
            Child.community_id == comm.id,
            PhysicalExamination.exam_date >= start,
            PhysicalExamination.exam_date <= end
        ).distinct().count()
        
        community_reports.append({
            'name': comm.name,
            'exams_count': comm_exams,
            'children_count': comm_children
        })
    
    return render_template('statistics/report.html',
                          start_date=start_date,
                          end_date=end_date,
                          exam_count=exam_count,
                          unique_children=unique_children,
                          eval_summary=eval_summary,
                          hemoglobin_summary=hemoglobin_summary,
                          avg_height=round(avg_height, 1) if avg_height else None,
                          avg_weight=round(avg_weight, 2) if avg_weight else None,
                          community_reports=community_reports)
