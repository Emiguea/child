from functools import wraps
from flask import flash, redirect, url_for, abort
from flask_login import current_user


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
