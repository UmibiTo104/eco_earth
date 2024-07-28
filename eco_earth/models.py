from accounts.models import CustomUser
from django.db import models
from django.utils import timezone

class Category(models.Model):
    name = models.CharField(verbose_name='カテゴリ',max_length=40)
    
    def __str__(self):
        return self.name

class Post(models.Model):
    # 投稿モデル
    
    user = models.ForeignKey(CustomUser,verbose_name='ユーザー',on_delete=models.CASCADE)
    category = models.ForeignKey(Category,verbose_name='カテゴリ',on_delete=models.PROTECT)
    title = models.CharField(verbose_name='タイトル',max_length=40)
    photo1 = models.ImageField(verbose_name='写真1',blank=True,null=True)
    photo2 = models.ImageField(verbose_name='写真2',blank=True,null=True)
    photo3 = models.ImageField(verbose_name='写真3',blank=True,null=True)
    photo4 = models.ImageField(verbose_name='写真4',blank=True,null=True)
    photo5 = models.ImageField(verbose_name='写真5',blank=True,null=True)
    video1 = models.FileField(verbose_name='動画1', blank=True, null=True)
    video2 = models.FileField(verbose_name='動画2', blank=True, null=True)
    video3 = models.FileField(verbose_name='動画3', blank=True, null=True)
    content = models.TextField(verbose_name='本文',blank=True,null=True)
    created_at = models.DateTimeField(verbose_name='作成日時',auto_now_add=True)
    updated_at = models.DateTimeField(verbose_name='更新日時',auto_now=True)
    like = models.ManyToManyField(CustomUser,related_name='related_post',blank=True)
    report = models.ManyToManyField(CustomUser,related_name='reported_post',blank=True)
    
    class Meta:
        verbose_name_plural = 'Post'
        
    def __str__(self):
        return self.title


    
class Comment(models.Model):
    # コメントモデル
    user = models.ForeignKey(CustomUser,verbose_name='ユーザー',on_delete=models.CASCADE)
    text = models.TextField(verbose_name='本文')
    target = models.ForeignKey(Post,on_delete=models.CASCADE,verbose_name='対象投稿')
    created_at = models.DateTimeField(verbose_name='作成日時',auto_now_add=True)
    likes = models.ManyToManyField(CustomUser, related_name='liked_comments', blank=True)
    parent_comment = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies')
    
    class Meta:
        verbose_name_plural = 'Comment'
    def __str__(self):
        return self.text[:20]
    
    def good_comment(self, user):
        """
        コメントにいいねを付けるメソッド
        """
        if user not in self.likes.all():
            self.likes.add(user)
        else:
            self.likes.remove(user)
            


class CheckItem(models.Model):
    item_name = models.CharField(max_length=100)
    weight = models.IntegerField(default=5)
    checked = models.BooleanField(default=False)

    def __str__(self):
        return self.item_name

class Daily_score(models.Model):
    user = models.ForeignKey(CustomUser,verbose_name='ユーザー',on_delete=models.CASCADE)
    daily_score = models.IntegerField(default=0)
    date = models.DateField(default=timezone.now)

class Total_score(models.Model):
    user = models.OneToOneField(CustomUser,verbose_name='ユーザー',on_delete=models.CASCADE)
    total_score = models.IntegerField(default=0)
    percent = models.IntegerField(default=0)
    

class Checked_item(models.Model):
    user = models.ForeignKey(CustomUser,verbose_name='ユーザー',on_delete=models.CASCADE)
    checked_item = models.ForeignKey(CheckItem, on_delete=models.CASCADE, null=True, blank=True, related_name='checked_items')
    not_checked_item = models.ForeignKey(CheckItem, on_delete=models.CASCADE, null=True, blank=True, related_name='not_checked_items')
    date = models.DateField(default=timezone.now)

    def __str__(self):
        return f"Checked: {self.checked_item}, Not Checked: {self.not_checked_item}"


class UserFollow(models.Model):
    user = models.ForeignKey(CustomUser,related_name='following',on_delete=models.CASCADE)
    followed_user = models.ForeignKey(CustomUser, related_name='followers', on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('user', 'followed_user')

    def __str__(self):
        return f"{self.user.username} follows {self.followed_user.username}"
    
    
class Profile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='profile')
    profile_image = models.ImageField(upload_to='profile_images/', blank=True, null=True)
    comment = models.TextField(max_length=100, blank=True, null=True)
    
    def __str__(self):
        return self.user.username 
    

class Question(models.Model):
    category = models.CharField(verbose_name='カテゴリ', max_length=40)
    question_text = models.TextField()
    choice_a = models.CharField()
    choice_b = models.CharField()
    choice_c = models.CharField()
    choice_d = models.CharField()
    correct_choice = models.CharField(max_length=1)  # 'a', 'b', 'c', 'd'のいずれかを正解として指定
    explanation = models.TextField()

    def __str__(self):
        return self.question_text

class UserCategoryScore(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    category = models.CharField(verbose_name='カテゴリ', max_length=40) 
    perfect_score_count = models.IntegerField(default=0)

    class Meta:
        unique_together = ('user', 'category')

    def __str__(self):
        return f'{self.user.username} - Category {self.category} - Perfect Scores: {self.perfect_score_count}'
    
class Notice_Setting_User(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='notice_setting_user')
    notice_setting = models.BooleanField(default=True)
    
    