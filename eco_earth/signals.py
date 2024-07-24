from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Profile
from accounts.models import CustomUser


#@receiver(post_save, sender=CustomUser): これはCustomUserモデルのpost_saveシグナルをリッスンする関数であることを示しています。つまり、CustomUserモデルのインスタンスが保存された後にこの関数が呼び出されます。
@receiver(post_save, sender=CustomUser)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)

@receiver(post_save, sender=CustomUser)
def save_user_profile(sender, instance, **kwargs):
    instance.profile.save()