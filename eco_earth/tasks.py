# tasks.py
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from .models import CustomUser, Daily_score, Notice_Setting_User
import time

@shared_task
def send_notice_email_to_users():
    # notice setting がオンのユーザーを取得
    users_to_notify = CustomUser.objects.filter(notice_setting_user__notice_setting=True)
    
    # チェックリスト機能でのチェックをしていないユーザーをフィルタリング
    users_to_email = []
    for user in users_to_notify:
        if not Daily_score.objects.filter(user=user, date=timezone.now().date()).exists():
            users_to_email.append(user)
    
    # メール送信バッチサイズ
    #batch_size = 10
    
    # ユーザーリストをバッチに分割して送信
    #for i in range(0, len(users_to_email), batch_size):
    for user in users_to_email:
        #batch = users_to_email[i:i + batch_size]
        #recipient_list = [user.email for user in batch]
        subject = 'エコチェックリストのリマインド'
        message = 'エコチェックリストのチェックがまだ行われていません。\n今日一日の自身のエコ活動を見直し、チェックましょう!\n\n以下のリンクからチェック\nhttps://eco-record.ecoearth-sns.com/'
        from_email = settings.DEFAULT_FROM_EMAIL

        send_mail(subject, message, from_email, [user.email])
        
        # 次のバッチ送信前に1秒間スリープ
        time.sleep(1)
