import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app
from extensions import db
from models import GrowthStandard, Community, MedicalStaff, Vaccine, VaccinationSchedule

def init_growth_standards():
    existing = GrowthStandard.query.first()
    if existing:
        print('生长标准数据已存在，跳过初始化')
        return
    
    print('正在初始化生长标准数据...')
    
    height_standards_male = [
        (0, 46.3, 48.2, 49.9, 50.5, 52.1, 53.3, 54.6),
        (1, 50.8, 52.8, 54.7, 55.6, 57.4, 58.7, 60.2),
        (2, 54.4, 56.4, 58.3, 59.6, 61.4, 62.8, 64.4),
        (3, 57.3, 59.4, 61.4, 62.5, 64.4, 65.9, 67.6),
        (4, 59.7, 61.8, 63.9, 65.1, 67.1, 68.7, 70.5),
        (5, 61.7, 63.9, 66.0, 67.2, 69.2, 70.8, 72.7),
        (6, 63.4, 65.7, 67.8, 69.2, 71.2, 72.9, 74.8),
        (7, 64.9, 67.2, 69.4, 70.6, 72.8, 74.5, 76.4),
        (8, 66.2, 68.5, 70.7, 72.0, 74.2, 75.9, 77.8),
        (9, 67.4, 69.7, 71.9, 73.3, 75.4, 77.2, 79.1),
        (10, 68.5, 70.8, 73.1, 74.4, 76.6, 78.4, 80.3),
        (11, 69.5, 71.8, 74.1, 75.5, 77.7, 79.5, 81.5),
        (12, 70.4, 72.8, 75.1, 76.5, 78.8, 80.6, 82.6),
        (18, 75.2, 77.8, 80.4, 81.5, 84.0, 86.0, 88.3),
        (24, 78.7, 81.6, 84.4, 85.7, 88.2, 90.3, 92.8),
        (30, 82.1, 85.1, 88.0, 89.5, 92.1, 94.3, 96.9),
        (36, 85.2, 88.3, 91.2, 92.8, 95.4, 97.6, 100.2),
    ]
    
    height_standards_female = [
        (0, 45.6, 47.4, 49.0, 49.9, 51.5, 52.7, 54.0),
        (1, 49.8, 51.7, 53.5, 54.6, 56.3, 57.6, 59.0),
        (2, 53.3, 55.3, 57.1, 58.4, 60.2, 61.6, 63.2),
        (3, 56.2, 58.2, 60.2, 61.4, 63.2, 64.7, 66.3),
        (4, 58.6, 60.6, 62.6, 63.9, 65.7, 67.1, 68.8),
        (5, 60.6, 62.6, 64.7, 66.0, 67.8, 69.3, 71.0),
        (6, 62.4, 64.5, 66.6, 67.8, 69.6, 71.1, 72.8),
        (7, 64.0, 66.1, 68.2, 69.5, 71.3, 72.8, 74.5),
        (8, 65.4, 67.5, 69.6, 71.0, 72.8, 74.3, 76.0),
        (9, 66.6, 68.7, 70.9, 72.2, 74.1, 75.6, 77.3),
        (10, 67.8, 69.9, 72.1, 73.4, 75.3, 76.8, 78.6),
        (11, 68.9, 71.0, 73.3, 74.6, 76.5, 78.0, 79.8),
        (12, 69.8, 72.0, 74.3, 75.6, 77.6, 79.2, 81.0),
        (18, 74.4, 76.9, 79.4, 80.7, 83.2, 85.0, 87.2),
        (24, 78.0, 80.7, 83.3, 84.8, 87.2, 89.2, 91.5),
        (30, 81.3, 84.1, 86.8, 88.3, 90.8, 92.8, 95.2),
        (36, 84.3, 87.2, 90.0, 91.6, 94.1, 96.2, 98.7),
    ]
    
    weight_standards_male = [
        (0, 2.5, 2.9, 3.3, 3.5, 3.9, 4.2, 4.6),
        (1, 3.4, 3.9, 4.4, 4.7, 5.2, 5.6, 6.0),
        (2, 4.4, 5.0, 5.6, 5.9, 6.5, 7.0, 7.6),
        (3, 5.2, 5.7, 6.4, 6.7, 7.3, 7.9, 8.5),
        (4, 5.8, 6.4, 7.0, 7.4, 8.0, 8.6, 9.2),
        (5, 6.4, 7.0, 7.5, 7.9, 8.5, 9.1, 9.8),
        (6, 6.9, 7.5, 8.1, 8.5, 9.1, 9.8, 10.5),
        (7, 7.4, 7.9, 8.6, 8.9, 9.6, 10.3, 11.0),
        (8, 7.8, 8.3, 8.9, 9.3, 10.0, 10.7, 11.5),
        (9, 8.1, 8.7, 9.3, 9.7, 10.4, 11.1, 11.8),
        (10, 8.4, 9.0, 9.7, 10.0, 10.7, 11.4, 12.2),
        (11, 8.7, 9.3, 9.9, 10.3, 11.0, 11.7, 12.5),
        (12, 9.0, 9.6, 10.2, 10.6, 11.3, 12.0, 12.8),
        (18, 10.3, 10.9, 11.7, 12.1, 13.0, 13.7, 14.7),
        (24, 11.4, 12.2, 13.0, 13.4, 14.3, 15.1, 16.2),
        (30, 12.6, 13.4, 14.3, 14.8, 15.8, 16.7, 17.8),
        (36, 13.6, 14.6, 15.6, 16.1, 17.2, 18.2, 19.4),
    ]
    
    weight_standards_female = [
        (0, 2.4, 2.8, 3.2, 3.4, 3.8, 4.0, 4.4),
        (1, 3.2, 3.6, 4.0, 4.3, 4.7, 5.1, 5.5),
        (2, 4.0, 4.5, 5.0, 5.3, 5.8, 6.2, 6.7),
        (3, 4.8, 5.3, 5.8, 6.1, 6.6, 7.1, 7.6),
        (4, 5.4, 5.9, 6.4, 6.7, 7.2, 7.7, 8.2),
        (5, 5.9, 6.4, 6.9, 7.2, 7.7, 8.2, 8.8),
        (6, 6.3, 6.8, 7.3, 7.6, 8.1, 8.6, 9.2),
        (7, 6.7, 7.2, 7.7, 8.0, 8.5, 9.0, 9.6),
        (8, 7.0, 7.5, 8.0, 8.3, 8.8, 9.4, 9.9),
        (9, 7.3, 7.8, 8.3, 8.6, 9.1, 9.7, 10.2),
        (10, 7.6, 8.1, 8.6, 8.9, 9.4, 10.0, 10.5),
        (11, 7.8, 8.3, 8.8, 9.1, 9.7, 10.2, 10.8),
        (12, 8.1, 8.5, 9.1, 9.4, 9.9, 10.5, 11.1),
        (18, 9.5, 10.1, 10.7, 11.0, 11.7, 12.3, 13.0),
        (24, 10.8, 11.5, 12.2, 12.6, 13.3, 14.0, 14.8),
        (30, 12.0, 12.7, 13.5, 13.9, 14.7, 15.4, 16.3),
        (36, 13.1, 13.9, 14.7, 15.2, 16.0, 16.8, 17.7),
    ]
    
    for age_months, p3, p10, p25, p50, p75, p90, p97 in height_standards_male:
        std = GrowthStandard(
            age_type='月龄',
            age_months=age_months,
            gender='男',
            indicator='身高',
            p3=p3, p10=p10, p25=p25, p50=p50, p75=p75, p90=p90, p97=p97,
            source='WHO'
        )
        db.session.add(std)
    
    for age_months, p3, p10, p25, p50, p75, p90, p97 in height_standards_female:
        std = GrowthStandard(
            age_type='月龄',
            age_months=age_months,
            gender='女',
            indicator='身高',
            p3=p3, p10=p10, p25=p25, p50=p50, p75=p75, p90=p90, p97=p97,
            source='WHO'
        )
        db.session.add(std)
    
    for age_months, p3, p10, p25, p50, p75, p90, p97 in weight_standards_male:
        std = GrowthStandard(
            age_type='月龄',
            age_months=age_months,
            gender='男',
            indicator='体重',
            p3=p3, p10=p10, p25=p25, p50=p50, p75=p75, p90=p90, p97=p97,
            source='WHO'
        )
        db.session.add(std)
    
    for age_months, p3, p10, p25, p50, p75, p90, p97 in weight_standards_female:
        std = GrowthStandard(
            age_type='月龄',
            age_months=age_months,
            gender='女',
            indicator='体重',
            p3=p3, p10=p10, p25=p25, p50=p50, p75=p75, p90=p90, p97=p97,
            source='WHO'
        )
        db.session.add(std)
    
    db.session.commit()
    print(f'已初始化 {len(height_standards_male) * 4} 条生长标准数据 (WHO标准)')

def init_default_community():
    from models import Community
    comm = Community.query.first()
    if not comm:
        comm = Community(
            name='示范社区卫生服务中心',
            address='请设置社区地址',
            contact_person='张医生',
            contact_phone='13800138000',
            description='儿童预防保健示范社区'
        )
        db.session.add(comm)
        
        staff = MedicalStaff(
            staff_no='S001',
            name='张保健',
            gender='男',
            title='主治医师',
            department='儿童保健科',
            phone='13800138001',
            community_id=1
        )
        db.session.add(staff)
        
        db.session.commit()
        print('已创建默认社区和医务人员示例数据')

def init_vaccines_and_schedules():
    existing_vaccine = Vaccine.query.first()
    if existing_vaccine:
        print('疫苗数据已存在，跳过初始化')
        return
    
    print('正在初始化疫苗和免疫规划数据...')
    
    vaccines_data = [
        ('乙肝疫苗', 'HepB', '一类', '预防乙型病毒性肝炎', '0.5ml', '肌内注射'),
        ('卡介苗', 'BCG', '一类', '预防结核病', '0.1ml', '皮内注射'),
        ('脊髓灰质炎灭活疫苗', 'IPV', '一类', '预防脊髓灰质炎', '0.5ml', '肌内注射'),
        ('脊髓灰质炎减毒活疫苗', 'bOPV', '一类', '预防脊髓灰质炎', '2滴', '口服'),
        ('百白破联合疫苗', 'DTaP', '一类', '预防百日咳、白喉、破伤风', '0.5ml', '肌内注射'),
        ('白破联合疫苗', 'DT', '一类', '预防白喉、破伤风', '0.5ml', '肌内注射'),
        ('麻腮风联合疫苗', 'MMR', '一类', '预防麻疹、腮腺炎、风疹', '0.5ml', '皮下注射'),
        ('乙脑减毒活疫苗', 'JE-L', '一类', '预防流行性乙型脑炎', '0.5ml', '皮下注射'),
        ('A群流脑多糖疫苗', 'MPSV-A', '一类', '预防A群脑膜炎球菌引起的流行性脑脊髓膜炎', '0.5ml', '皮下注射'),
        ('A群C群流脑多糖疫苗', 'MPSV-AC', '一类', '预防A群、C群脑膜炎球菌引起的流行性脑脊髓膜炎', '0.5ml', '皮下注射'),
        ('甲肝减毒活疫苗', 'HepA-L', '一类', '预防甲型病毒性肝炎', '1.0ml', '皮下注射'),
        ('流感疫苗', 'Flu', '二类', '预防流行性感冒', '0.25ml/0.5ml', '肌内注射'),
        ('水痘疫苗', 'Var', '二类', '预防水痘', '0.5ml', '皮下注射'),
        ('肺炎球菌疫苗', 'PCV', '二类', '预防肺炎球菌感染', '0.5ml', '肌内注射'),
        ('手足口病疫苗', 'EV71', '二类', '预防肠道病毒71型引起的手足口病', '0.5ml', '肌内注射'),
        ('轮状病毒疫苗', 'RV', '二类', '预防轮状病毒引起的婴幼儿腹泻', '2ml/3ml', '口服'),
    ]
    
    vaccine_map = {}
    for name, code, vtype, desc, dosage, route in vaccines_data:
        vaccine = Vaccine(
            name=name,
            code=code,
            vaccine_type=vtype,
            description=desc,
            dosage=dosage,
            route=route
        )
        db.session.add(vaccine)
        vaccine_map[code] = vaccine
    
    db.session.flush()
    
    schedules_data = [
        ('HepB', 1, 0, '出生时', 0, 1),
        ('HepB', 2, 1, '1月龄', 30, 2),
        ('HepB', 3, 6, '6月龄', 150, 3),
        
        ('BCG', 1, 0, '出生时', 0, 1),
        
        ('IPV', 1, 2, '2月龄', 60, 1),
        
        ('bOPV', 1, 3, '3月龄', 30, 2),
        ('bOPV', 2, 4, '4月龄', 30, 3),
        ('bOPV', 3, 48, '4周岁', 1460, 4),
        
        ('DTaP', 1, 3, '3月龄', 30, 1),
        ('DTaP', 2, 4, '4月龄', 30, 2),
        ('DTaP', 3, 5, '5月龄', 30, 3),
        ('DTaP', 4, 18, '18月龄', 390, 4),
        
        ('DT', 1, 72, '6周岁', 1970, 1),
        
        ('MMR', 1, 8, '8月龄', 240, 1),
        ('MMR', 2, 18, '18月龄', 300, 2),
        
        ('JE-L', 1, 8, '8月龄', 240, 1),
        ('JE-L', 2, 24, '2周岁', 480, 2),
        
        ('MPSV-A', 1, 6, '6月龄', 180, 1),
        ('MPSV-A', 2, 9, '9月龄', 90, 2),
        
        ('MPSV-AC', 1, 36, '3周岁', 970, 1),
        ('MPSV-AC', 2, 72, '6周岁', 1080, 2),
        
        ('HepA-L', 1, 18, '18月龄', 540, 1),
    ]
    
    for vaccine_code, dose_number, age_months, age_desc, interval_days, priority in schedules_data:
        vaccine = vaccine_map.get(vaccine_code)
        if vaccine:
            schedule = VaccinationSchedule(
                vaccine_id=vaccine.id,
                dose_number=dose_number,
                age_months=age_months,
                age_description=age_desc,
                interval_days=interval_days,
                priority=priority
            )
            db.session.add(schedule)
    
    db.session.commit()
    print(f'已初始化 {len(vaccines_data)} 种疫苗和 {len(schedules_data)} 条免疫规划数据')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        init_growth_standards()
        init_default_community()
        init_vaccines_and_schedules()
        print('数据初始化完成！')
