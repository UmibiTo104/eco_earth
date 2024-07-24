from .settings_common import *

SECRET_KEY = 'django-insecure-lrsw*of=70hd(y_$gs7b10^ttyypkaz30i*3k3dht9ur2gu3^u'

DEBUG = True

ALLOWED_HOSTS = []

# ロギングの設定
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    
    # ロガーの設定
    'loggers':{
        # djangoが利用するロガー
        'django':{
            'handlers':['console'],
            'level':'INFO',
        },
        # eco_earthアプリケーションが利用するロガー
        'eco_earth':{
            'handlers':['console'],
            'level':'DEBUG',
        },
    },
    
    # ハンドラの設定
    'handlers':{
        'console':{
            'level':'DEBUG',
            'class':'logging.StreamHandler',
            'formatter':'dev',
        },
    },
    
    # フォーマッタの設定
    'formatters':{
        'dev':{
            'format':'\t'.join([
                '%(asctime)s',
                '[%(levelname)s]',
                '%(pathname)s(Line:%(lineno)d)',
                '%(message)s'
            ])
        },
    }
}

EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

MEDIA_ROOT = os.path.join(BASE_DIR,'media')