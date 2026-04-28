import re
from datetime import datetime
from functools import wraps
from flask import flash, redirect, url_for, abort
from flask_login import current_user
from markupsafe import escape, Markup


def parse_date_safe(date_str, fmt='%Y-%m-%d', default=None):
    """
    安全地解析日期字符串，不会抛出异常
    如果解析失败，返回默认值
    
    参数:
        date_str: 日期字符串
        fmt: 日期格式，默认为 '%Y-%m-%d'
        default: 解析失败时返回的默认值
    
    返回:
        解析成功返回 date 对象，失败返回 default
    """
    if not date_str:
        return default
    
    date_str = str(date_str).strip()
    if not date_str:
        return default
    
    try:
        return datetime.strptime(date_str, fmt).date()
    except (ValueError, TypeError):
        return default


def validate_date(date_str, fmt='%Y-%m-%d', allow_empty=True):
    """
    验证日期格式是否正确
    返回 (is_valid, result_or_error_message)
    
    参数:
        date_str: 日期字符串
        fmt: 日期格式
        allow_empty: 是否允许为空
    
    返回:
        (True, date对象) 或 (False, 错误信息)
    """
    if not date_str:
        if allow_empty:
            return True, None
        else:
            return False, '日期不能为空'
    
    date_str = str(date_str).strip()
    if not date_str:
        if allow_empty:
            return True, None
        else:
            return False, '日期不能为空'
    
    try:
        parsed_date = datetime.strptime(date_str, fmt).date()
        return True, parsed_date
    except ValueError as e:
        return False, f'日期格式不正确，请使用 {fmt.replace("%Y", "年").replace("%m", "月").replace("%d", "日")} 格式（如：2024-01-15）'


def admin_required(f):
    """
    装饰器：要求当前用户是管理员
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('login'))
        
        if current_user.role != 'admin':
            flash('只有管理员可以执行此操作', 'danger')
            return redirect(url_for('index'))
        
        return f(*args, **kwargs)
    return decorated_function


def admin_or_self_required(user_id_param='user_id'):
    """
    装饰器：要求当前用户是管理员或正在操作自己的账户
    参数: user_id_param - 路由中用户ID的参数名
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('login'))
            
            user_id = kwargs.get(user_id_param)
            
            if current_user.role != 'admin' and current_user.id != user_id:
                flash('无权执行此操作', 'danger')
                return redirect(url_for('index'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def is_admin():
    """检查当前用户是否是管理员"""
    return current_user.is_authenticated and current_user.role == 'admin'


def can_edit_user(user_id):
    """检查当前用户是否可以编辑指定用户"""
    if not current_user.is_authenticated:
        return False
    return is_admin() or current_user.id == user_id


def get_safe_user_updates(request_form, is_admin=False):
    """
    安全地获取用户更新字段
    根据用户权限返回允许更新的字段字典
    """
    updates = {}
    
    updates['real_name'] = request_form.get('real_name', '').strip()
    
    if is_admin:
        updates['role'] = request_form.get('role', 'staff')
        updates['community_id'] = request_form.get('community_id', type=int)
        updates['is_active'] = request_form.get('is_active') == 'on'
    
    return updates


def validate_user_creation(request_form):
    """
    验证创建用户的请求
    返回 (is_valid, error_message, user_data)
    """
    username = request_form.get('username', '').strip()
    password = request_form.get('password', '')
    password_confirm = request_form.get('password_confirm', '')
    
    if not username:
        return False, '用户名不能为空', None
    
    if not password:
        return False, '密码不能为空', None
    
    if password != password_confirm:
        return False, '两次输入的密码不一致', None
    
    user_data = {
        'username': username,
        'real_name': request_form.get('real_name', '').strip(),
        'role': request_form.get('role', 'staff'),
        'community_id': request_form.get('community_id', type=int),
        'password': password
    }
    
    return True, None, user_data


SAFE_NAME_PATTERN = re.compile(r'^[\u4e00-\u9fa5a-zA-Z0-9\s·]+$')
SAFE_ID_CARD_PATTERN = re.compile(r'^[0-9Xx]+$')
SAFE_PHONE_PATTERN = re.compile(r'^[0-9\-+()\s]+$')
SAFE_ADDRESS_PATTERN = re.compile(r'^[\u4e00-\u9fa5a-zA-Z0-9\s\-_#，。、《》（）()]+$')
SAFE_TEXT_PATTERN = re.compile(r'^[\u4e00-\u9fa5a-zA-Z0-9\s\-_，。、；：""''《》（）()\n]+$')


def sanitize_input(value, max_length=None):
    """
    清理用户输入，防止 XSS 攻击
    - 移除 HTML 标签
    - 转义特殊字符
    - 限制长度
    """
    if value is None:
        return None
    
    value = str(value).strip()
    
    value = re.sub(r'<[^>]*>', '', value)
    
    if max_length and len(value) > max_length:
        value = value[:max_length]
    
    return value


def sanitize_search_query(value, max_length=100):
    """
    清理搜索查询参数
    - 移除危险字符
    - 限制长度
    """
    if value is None:
        return ''
    
    value = str(value).strip()
    
    dangerous_chars = ['<', '>', '"', "'", '\\', '`', '{', '}', '[', ']']
    for char in dangerous_chars:
        value = value.replace(char, '')
    
    if len(value) > max_length:
        value = value[:max_length]
    
    return value


def validate_name(name, max_length=50):
    """
    验证姓名格式
    - 只允许中文、英文、数字、空格、·
    - 长度限制
    """
    if not name:
        return False, '姓名不能为空'
    
    name = name.strip()
    
    if len(name) > max_length:
        return False, f'姓名不能超过{max_length}个字符'
    
    if not SAFE_NAME_PATTERN.match(name):
        return False, '姓名格式不正确，只能包含中文、英文、数字和空格'
    
    return True, name


def validate_phone(phone, max_length=20):
    """
    验证电话号码格式
    """
    if not phone:
        return True, ''
    
    phone = phone.strip()
    
    if len(phone) > max_length:
        return False, f'电话号码不能超过{max_length}个字符'
    
    if not SAFE_PHONE_PATTERN.match(phone):
        return False, '电话号码格式不正确'
    
    return True, phone


def validate_id_card(id_card):
    """
    验证身份证号码格式
    """
    if not id_card:
        return True, None
    
    id_card = id_card.strip().upper()
    
    if len(id_card) not in [15, 18]:
        return False, '身份证号码长度不正确'
    
    if not SAFE_ID_CARD_PATTERN.match(id_card):
        return False, '身份证号码格式不正确'
    
    if len(id_card) == 18:
        weights = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
        check_codes = ['1', '0', 'X', '9', '8', '7', '6', '5', '4', '3', '2']
        
        try:
            total = sum(int(id_card[i]) * weights[i] for i in range(17))
            check_code = check_codes[total % 11]
            if id_card[17] != check_code:
                return False, '身份证号码校验码不正确'
        except (ValueError, IndexError):
            return False, '身份证号码格式不正确'
    
    return True, id_card


def validate_text(text, max_length=500, allow_empty=True):
    """
    验证文本内容格式
    """
    if not text:
        if allow_empty:
            return True, ''
        else:
            return False, '内容不能为空'
    
    text = text.strip()
    
    if len(text) > max_length:
        return False, f'内容不能超过{max_length}个字符'
    
    if '<' in text or '>' in text or 'javascript:' in text.lower():
        return False, '内容包含不允许的字符'
    
    return True, text


def safe_html(value):
    """
    安全地将值转换为 HTML 转义后的字符串
    用于在模板中显式转义
    """
    if value is None:
        return Markup('')
    return Markup(escape(str(value)))
