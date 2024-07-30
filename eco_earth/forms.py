import os
from django.core.mail import EmailMessage
from django import forms
from .models import Post,Comment,Category,CheckItem,Profile,CustomUser
from django.core.exceptions import ValidationError


class InquiryForm(forms.Form):
    name = forms.CharField(label='氏名',max_length=30)
    email = forms.EmailField(label="メールアドレス")
    title = forms.CharField(label='件名',max_length=30)
    message = forms.CharField(label="メッセージ",widget=forms.Textarea)
    
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        
        self.fields['name'].widget.attrs['class'] = 'form-control'
        self.fields['name'].widget.attrs['placeholder'] = '氏名をここに入力してください。'
        self.fields['email'].widget.attrs['class'] = 'form-control'
        self.fields['email'].widget.attrs['placeholder'] = 'メールアドレスをここに入力してください。'
        self.fields['title'].widget.attrs['class'] = 'form-control'
        self.fields['title'].widget.attrs['placeholder'] = '件名をここに入力してください。'
        self.fields['message'].widget.attrs['class'] = 'form-control'
        self.fields['message'].widget.attrs['placeholder'] = 'メッセージをここに入力してください。'
        
    def send_email(self):
        name = self.cleaned_data['name']
        email = self.cleaned_data['email']  
        title = self.cleaned_data['title']  
        message = self.cleaned_data['message']
        
        subject = 'お問い合わせ{}'.format(title)
        message = '送信者名:{0}\nメールアドレス:{1}\nメッセージ:\n{2}'.format(name,email,message)
        from_email = os.environ.get('FROM_EMAIL')
        to_list = [
            os.environ.get('FROM_EMAIL')
        ]  
        cc_list = [
            email
        ]
        
        message = EmailMessage(subject=subject,body=message,from_email=from_email,to=to_list,cc=cc_list)
        message.send()

class CreateForm(forms.ModelForm):
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        label='カテゴリ',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    class Meta:
        model = Post
        fields = ('title','category','content','photo1','photo2','photo3','photo4','photo5',
                  'video1','video2','video3')
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
    
    def clean(self):
        cleaned_data = super().clean()
        video_fields = ['video1', 'video2', 'video3']
        image_fields = ['photo1', 'photo2', 'photo3', 'photo4', 'photo5']
        print("Initial cleaned_data:", cleaned_data)
        for field_name in video_fields:
            file = cleaned_data.get(field_name)
            if file:
                if not file.name.endswith(('.mp4', '.avi', '.mov','.MOV','.MP4','.AVI')):
                    self.add_error(field_name, '動画以外のファイルはアップロードできません。')
                    
        for field_name in image_fields:
            file = cleaned_data.get(field_name)
            if file:
                if not file.name.endswith(('.png', '.jpg', '.jpeg', '.gif','.JPG','.PNG')):
                    self.add_error(field_name, '画像以外のファイルはアップロードできません。')  
        
        # 画像フィールドの順序を調整
        images = [cleaned_data.get(field) for field in image_fields if cleaned_data.get(field) ]
        print("Images list (debug):", images)  # デバッグ用にimagesリストを出力
        for i, field_name in enumerate(image_fields):
            if i < len(images):
                cleaned_data[field_name] = images[i]
            else:
                cleaned_data[field_name] = False #false=Noneみたいになっている
        print("Adjusted cleaned_data (debug):", cleaned_data)  # 最終的なcleaned_dataを出力
        
        # 画像フィールドの順序を調整
        videos = [cleaned_data.get(field) for field in video_fields if cleaned_data.get(field) ]
        for i, field_name in enumerate(video_fields):
            if i < len(videos):
                cleaned_data[field_name] = videos[i]
            else:
                cleaned_data[field_name] = False #false=Noneみたいになっている
                
        return cleaned_data
    
class CommentCreateForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ('text',)  # 'user'フィールドを含める
        exclude = ('target', 'created_at','user',)
        widgets = {'user': forms.HiddenInput(),}  # ユーザー情報は隠しフィールドとする
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
            

class CheckItemForm(forms.Form):
    check_items = forms.ModelMultipleChoiceField(
        queryset=CheckItem.objects.filter(checked=False),
        widget=forms.CheckboxSelectMultiple,
        required=False
    )

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)  # 引数から 'user' を取り出す
        super(CheckItemForm, self).__init__(*args, **kwargs)
        self.fields['check_items'].queryset = CheckItem.objects.filter(checked=False)
        
        
class ProfileForm(forms.ModelForm):
    username = forms.CharField(max_length=15, required=True)  # CustomUserのusernameフィールドを追加
    
    class Meta:
        model = Profile
        fields = ['username', 'comment', 'profile_image']  # usernameフィールドを追加

    def __init__(self, *args, **kwargs):
        super(ProfileForm, self).__init__(*args, **kwargs)
        # フォーム初期化時に現在のusernameを設定
        self.fields['username'].initial = self.instance.user.username
    
    def clean_username(self):
        username = self.cleaned_data['username']
        user_id = self.instance.user.id  # 現在のユーザーのIDを取得

        if CustomUser.objects.filter(username=username).exclude(id=user_id).exists():
            raise ValidationError("このユーザー名は既に使用されています。別の名前を選んでください。")
        
        return username

    def save(self, commit=True):
        # Profileインスタンスを保存する前に、CustomUserのusernameを更新
        profile = super(ProfileForm, self).save(commit=False)
        profile.user.username = self.cleaned_data['username']
        if commit:
            profile.user.save()  # CustomUserインスタンスを保存
            profile.save()       # Profileインスタンスを保存
        return profile
    
