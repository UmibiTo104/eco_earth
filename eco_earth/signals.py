from django.db.models.signals import post_save
from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from .models import Profile, Notice_Setting_User
from accounts.models import CustomUser


#@receiver(post_save, sender=CustomUser): これはCustomUserモデルのpost_saveシグナルをリッスンする関数であることを示しています。つまり、CustomUserモデルのインスタンスが保存された後にこの関数が呼び出されます。
@receiver(post_save, sender=CustomUser)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)

@receiver(post_save, sender=CustomUser)
def save_user_profile(sender, instance, **kwargs):
    instance.profile.save()
    
@receiver(user_logged_in)
def create_notice_setting_user(sender, request, user, **kwargs):
    # ユーザーに対応する Notice_Setting_User が存在しない場合に作成
    Notice_Setting_User.objects.get_or_create(user=user)