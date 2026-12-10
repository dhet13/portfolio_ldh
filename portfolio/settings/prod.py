"""
Django production settings
운영 환경(Railway, 기타 배포 플랫폼)을 위한 설정
"""
from .base import *

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = config('DEBUG', default=False, cast=bool)

# Railway 배포 환경 지원
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1').split(',')

if 'RAILWAY_ENVIRONMENT' in os.environ:
    # Add the specific domain provided by Railway
    railway_domain = os.environ.get('RAILWAY_PUBLIC_DOMAIN')
    if railway_domain and railway_domain not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(railway_domain)
    
    # Add wildcards for Railway's domains to be safe
    ALLOWED_HOSTS.extend([
        '.railway.app',
        '.up.railway.app',
    ])

# CSRF 설정: 와일드카드(*.railway.app)는 남의 Railway 앱까지 신뢰하므로, 실제 서비스 도메인만 허용
CSRF_TRUSTED_ORIGINS = [f'https://{h}' for h in ALLOWED_HOSTS if h and not h.startswith('.') and h not in ('localhost', '127.0.0.1')]

# 운영 환경 데이터베이스 (DATABASE_URL 환경 변수 사용)
DATABASES = {
    'default': dj_database_url.config(
        default=config('DATABASE_URL', default='sqlite:///db.sqlite3'),
        conn_max_age=600,
        conn_health_checks=True,
    )
}

# WhiteNoise 정적 파일 압축 및 캐싱
STORAGES['staticfiles'] = {'BACKEND': 'whitenoise.storage.StaticFilesStorage'}

# 보안 설정
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = config('SECURE_SSL_REDIRECT', default=True, cast=bool)
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

# HSTS 설정 (HTTPS Strict Transport Security)
SECURE_HSTS_SECONDS = 31536000  # 1년
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
