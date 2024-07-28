from django.contrib import admin
from django.urls import path, include
from django.contrib.staticfiles.urls import static
from .import settings_common,settings_dev

urlpatterns = [
    #path('admin/', admin.site.urls),#管理サイトの旧URLはコメントアウト
    path('cmd/', admin.site.urls), #管理サイトの新URLを登録
    path('', include('eco_earth.urls')),
    path('accounts/', include('allauth.urls')),
]

# 開発サーバーでメディアを配信できるようにする設定
urlpatterns += static(settings_common.MEDIA_URL,
                      document_root=settings_dev.MEDIA_ROOT)
