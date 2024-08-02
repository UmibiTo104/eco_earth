from .settings_common import *
import json
from celery.schedules import crontab

#本番運用環境用にセキュリティーを生成し環境変数から読み込む
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY')

#デバックモードを有効にするかどうか(本番運用では必ずFalseにする)
DEBUG = False

#許可するホスト名のリスト
ALLOWED_HOSTS = [os.environ.get('ALLOWED_HOSTS')]

#静的ファイルを配置する場所
STATIC_ROOT = '/usr/share/nginx/html/static'
MEDIA_ROOT = '/usr/share/nginx/html/media'

#Amazon SES関連設定
AWS_SES_ACCESS_KEY_ID = os.environ.get('AWS_SES_ACCESS_KEY_ID')
AWS_SES_SECRET_ACCESS_KEY = os.environ.get('AWS_SES_SECRET_ACCESS_KEY')
EMAIL_BACKEND = 'django_ses.SESBackend'
EMAIL_HOST = 'email-smtp.us-east-1.amazonaws.com'  # SESのSMTPエンドポイント
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.environ.get('AWS_SES_SMTP_USER')
EMAIL_HOST_PASSWORD = os.environ.get('AWS_SES_SMTP_PASSWORD')
DEFAULT_FROM_EMAIL = os.environ.get('FROM_EMAIL','noreply@mail.ecoearth-sns.com')
AWS_SES_REGION_NAME = 'us-east-1'


CELERY_ACCEPT_CONTENT = json.loads(os.environ.get('CELERY_ACCEPT_CONTENT','["json"]'))
CELERY_TASK_SERIALIZER = os.environ.get('CELERY_TASK_SERIALIZER','json')
CELERY_RESULT_SERIALIZER = os.environ.get('CELERY_RESULT_SERIALIZER','json')
CELERY_TIMEZONE = os.environ.get('CELERY_TIMEZONE','Asia/Tokyo')

# Celery の設定
CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL','redis://127.0.0.1:6379/0')
CELERY_RESULT_BACKEND = os.environ.get('CELERY_RESULT_BACKEND','redis://127.0.0.1:6379/0')

#ロギング
LOGGING = {
    'version':1,
    'disable_existing_loggers':False,
    
    #ロガー設定
    'loggers':{
        #Djangoが利用するロガー
        'django':{
            'handlers':['file'],
            'level':'INFO',
        },
        #eco_earthアプリケーションが利用するロガー
        'eco_earth':{
            'handlers':['file'],
            'level':'INFO',
        },
    },
    #ハンドラの設定
    'handlers':{
        'file':{
            'level':'INFO',
            'class':'logging.handlers.TimedRotatingFileHandler',
            'filename': os.path.join(BASE_DIR,'logs/django.log'),
            'formatter': 'prod',
            'when':'D',#ログローテーション間隔(新しいファイルへの切り替え)間隔の単位(D=日)
            'interval': 1, #ログローテーション間隔(1日単位)
            'backupCount': 7, #保存しておくログファイル数
        },
    },
    #フォーマッタの設定
    'formatters':{
        'prod':{
            'format': '\t'.join(['%(asctime)s','[%(levelname)s]','%(pathname)s(Line:%(lineno)d)','%(message)s'])
        },
    }
}

#セキュリティ関連設定
#security.W004
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
#security.W008
SECURE_SSL_REDIRECT = True
#security.W012
SESSION_COOKIE_SECURE = True
#security.W016
CSRF_COOKIE_SECURE = True
#security.W021
SECURE_HSTS_PRELOAD = True

#beat_schedule チェック促進通知メールを送信する時刻設定
def get_beat_schedule():
    send_notice_email_enabled = os.environ.get('SEND_NOTICE_EMAIL_ENABLED', 'True') == 'True'

    beat_schedule = {}

    if send_notice_email_enabled:
        beat_schedule['send_notice_email_to_users'] = {
            'task': 'eco_earth.tasks.send_notice_email_to_users',
            'schedule': crontab(hour=20, minute=0, day_of_week='*'),
        }

    return beat_schedule

CELERY_BEAT_SCHEDULE = get_beat_schedule()


