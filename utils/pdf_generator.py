import io
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm, cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT

def generate_vaccination_certificate_pdf(child, records, reminders, community):
    buffer = io.BytesIO()
    
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=15*mm,
        leftMargin=15*mm,
        topMargin=15*mm,
        bottomMargin=15*mm
    )
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'TitleCenter',
        parent=styles['Title'],
        alignment=TA_CENTER,
        fontSize=18,
        spaceAfter=10
    )
    subtitle_style = ParagraphStyle(
        'SubtitleCenter',
        parent=styles['Heading2'],
        alignment=TA_CENTER,
        fontSize=14,
        spaceAfter=20
    )
    normal_style = ParagraphStyle(
        'NormalLeft',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=6
    )
    small_style = ParagraphStyle(
        'SmallText',
        parent=styles['Normal'],
        fontSize=8,
        textColor=colors.gray
    )
    
    elements = []
    
    elements.append(Paragraph('儿童预防接种证', title_style))
    elements.append(Paragraph('ELECTRONIC VACCINATION CERTIFICATE', subtitle_style))
    elements.append(Spacer(1, 0.5*cm))
    
    child_info = [
        ['<b>儿童姓名</b>', child.name, '<b>性别</b>', child.gender],
        ['<b>出生日期</b>', str(child.birth_date), '<b>月龄</b>', f'{calculate_age_months(child.birth_date)}个月'],
        ['<b>身份证号</b>', child.id_card or '未登记', '<b>儿童编号</b>', child.child_no or '未分配'],
        ['<b>家庭住址</b>', child.address or '未登记', '', ''],
        ['<b>父亲姓名</b>', child.father_name or '未登记', '<b>母亲姓名</b>', child.mother_name or '未登记'],
        ['<b>联系电话</b>', child.phone or child.father_phone or child.mother_phone or '未登记', '', ''],
        ['<b>管理社区</b>', community.name if community else '未分配', '<b>发证日期</b>', datetime.now().strftime('%Y-%m-%d')],
    ]
    
    child_table_data = []
    for row in child_info:
        child_table_data.append([Paragraph(cell, normal_style) if cell else '' for cell in row])
    
    child_table = Table(child_table_data, colWidths=[3*cm, 5*cm, 3*cm, 5*cm])
    child_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.gray),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightblue),
        ('BACKGROUND', (0, 1), (-1, 1), colors.white),
        ('BACKGROUND', (0, 2), (-1, 2), colors.lightblue),
        ('BACKGROUND', (0, 3), (-1, 3), colors.white),
        ('BACKGROUND', (0, 4), (-1, 4), colors.lightblue),
        ('BACKGROUND', (0, 5), (-1, 5), colors.white),
        ('BACKGROUND', (0, 6), (-1, 6), colors.lightblue),
    ]))
    
    elements.append(child_table)
    elements.append(Spacer(1, 1*cm))
    
    elements.append(Paragraph('<b>一、疫苗接种记录</b>', styles['Heading2']))
    elements.append(Spacer(1, 0.3*cm))
    
    if records:
        record_headers = ['序号', '疫苗名称', '剂次', '接种日期', '批号', '接种单位', '接种人员', '备注']
        record_data = [record_headers]
        
        for idx, record in enumerate(records, 1):
            row = [
                str(idx),
                record.vaccine.name if record.vaccine else '未知',
                f'第{record.dose_number}剂',
                str(record.vaccination_date),
                record.batch_number or '-',
                record.vaccinator_name or '-',
                record.vaccinator_name or '-',
                record.remarks or '-'
            ]
            record_data.append(row)
        
        record_table = Table(record_data, colWidths=[1*cm, 3.5*cm, 1.5*cm, 2.5*cm, 2*cm, 2.5*cm, 2*cm, 3*cm])
        record_table.setStyle(TableStyle([
            ('BOX', (0, 0), (-1, -1), 1, colors.black),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.gray),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
        ]))
        
        elements.append(record_table)
    else:
        elements.append(Paragraph('暂无接种记录', normal_style))
    
    elements.append(Spacer(1, 1*cm))
    
    if reminders:
        elements.append(Paragraph('<b>二、待接种计划</b>', styles['Heading2']))
        elements.append(Spacer(1, 0.3*cm))
        
        reminder_headers = ['疫苗名称', '剂次', '应接种日期', '状态', '备注']
        reminder_data = [reminder_headers]
        
        for reminder in reminders:
            status_text = {'pending': '待接种', 'upcoming': '即将到期', 'overdue': '已逾期'}.get(reminder.status, '待接种')
            row = [
                reminder.vaccine.name if reminder.vaccine else '未知',
                f'第{reminder.schedule.dose_number if reminder.schedule else 1}剂',
                str(reminder.due_date),
                status_text,
                '-'
            ]
            reminder_data.append(row)
        
        reminder_table = Table(reminder_data, colWidths=[4*cm, 2*cm, 3*cm, 2.5*cm, 6.5*cm])
        reminder_table.setStyle(TableStyle([
            ('BOX', (0, 0), (-1, -1), 1, colors.black),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.gray),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('BACKGROUND', (0, 0), (-1, 0), colors.darkgreen),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ]))
        
        elements.append(reminder_table)
    
    elements.append(Spacer(1, 2*cm))
    
    footer_data = [
        ['────────────────────', '', '────────────────────'],
        ['接种单位盖章', '', '经办人签字'],
        ['', '', ''],
        ['', '', '日期：' + datetime.now().strftime('%Y年%m月%d日')],
    ]
    
    footer_table = Table(footer_data, colWidths=[5*cm, 4*cm, 7*cm])
    footer_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    
    elements.append(footer_table)
    
    elements.append(Spacer(1, 1*cm))
    elements.append(Paragraph('※ 本证为电子接种证，与纸质接种证具有同等效力', small_style))
    elements.append(Paragraph(f'※ 生成时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}', small_style))
    elements.append(Paragraph('※ 如有疑问，请咨询当地预防接种门诊', small_style))
    
    doc.build(elements)
    buffer.seek(0)
    
    return buffer

def calculate_age_months(birth_date):
    today = datetime.now().date()
    return (today.year - birth_date.year) * 12 + (today.month - birth_date.month)
