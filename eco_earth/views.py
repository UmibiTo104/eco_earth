import json
from typing import Any
from django.db.models.query import QuerySet
from django.db.models import Count,Q,Sum
from functools import reduce
from operator import and_
from django.shortcuts import render,get_object_or_404,redirect
from django.views import generic,View
from .forms import InquiryForm, CreateForm,CommentCreateForm,CheckItemForm,ProfileForm
import logging
from django.urls import reverse_lazy,reverse
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin,UserPassesTestMixin
from .models import Post,CustomUser,Comment,Category,CheckItem, Daily_score, Total_score, Checked_item,UserFollow,Profile,UserCategoryScore,Question,Notice_Setting_User
from django.http import JsonResponse,HttpResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.views.generic.edit import FormView
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.decorators import login_required
from django.utils.safestring import mark_safe

logger = logging.getLogger(__name__)




class OnlyYouMixin(UserPassesTestMixin):
    raise_exception = True
    
    def test_func(self):
        # urlに埋め込められた主キーからpostデータを１件取得。取得できなかった場合は404エラー
        post = get_object_or_404(Post, pk=self.kwargs['pk'])
        # ログインユーザーと投稿の作成ユーザーを比較し、異なればraise_exceptionの設定に従う
        return self.request.user == post.user
    
        
class IndexView(generic.TemplateView):
    template_name = "index.html" 
    
    # 一日一回チェックしたら、もうチェックできないようにする
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        date_now = timezone.localtime(timezone.now())
        date = date_now.date()
        context['date_now'] = date
        user = self.request.user
        if user.is_authenticated:
            daily_score = Daily_score.objects.filter(user=user).filter(date=date).first()#first()を使用して最初のオブジェクトを取得し、存在しない場合はNoneを返します。
            context['daily_score'] = daily_score
        return context
   
    
class InquiryView(generic.FormView):
    template_name = "inquiry.html"
    form_class = InquiryForm
    success_url = reverse_lazy('eco_earth:inquiry')
    
    def form_valid(self,form):
        form.send_email()
        messages.success(self.request,'メッセージを送信しました。')
        logger.info('Inquiry sent by {}'.format(form.cleaned_data['name']))
        return super().form_valid(form)

class CalendarView(LoginRequiredMixin,generic.TemplateView):
    template_name = "calendar.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        checked_items = Checked_item.objects.filter(user=self.request.user)
        
        # データを辞書形式で格納
        check_data = {}
        for item in checked_items:
            date_str = item.date.strftime('%Y-%m-%d')
            if date_str not in check_data:
                check_data[date_str] = {'checked': [], 'not_checked': []}
            if item.checked_item:
                check_data[date_str]['checked'].append(item.checked_item.item_name)
            if item.not_checked_item:
                check_data[date_str]['not_checked'].append(item.not_checked_item.item_name)
        
        context['check_data'] = mark_safe(json.dumps(check_data))
        return context
class Notice_SettingView(LoginRequiredMixin,generic.TemplateView):
    template_name = "setting.html"
    
@login_required
def toggle_notice_setting(request):
    notice_setting_user,created = Notice_Setting_User.objects.get_or_create(user=request.user)
    notice_setting_user.notice_setting = not notice_setting_user.notice_setting
    notice_setting_user.save()
    return JsonResponse({'notice_setting': notice_setting_user.notice_setting})
    
class Eco_LearningView(LoginRequiredMixin,generic.TemplateView):
    template_name = "eco_learning.html"  
    
    def get_context_data(self,**kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        # 必要に応じて、カテゴリごとのUserCategoryScoreを作成
        categories = Question.objects.values_list('category', flat=True).distinct()
        for category in categories:
            UserCategoryScore.objects.get_or_create(user=user, category=category)
        questions = UserCategoryScore.objects.filter(user=user)
        context['questions'] = questions
        return context

@login_required
def eco_learning_question(request, category, question_num,correct_counts):
    # カテゴリ内の質問を取得
    questions = Question.objects.filter(category=category)
    total_questions = questions.count()
    
    if question_num > total_questions:
        return redirect(reverse('score_result', kwargs={'category': category,'correct_counts':correct_counts}))
    
    
    question = questions[question_num - 1]  # 0インデックスなので -1
    
    if request.method == 'POST':
        selected_choice = request.POST.get('choice')
        if selected_choice == question.correct_choice:
            correct = True
            correct_counts += 1
        else:
            correct = False
            
        if correct_counts == 5:
                # 満点完了時の処理
                user_score, created = UserCategoryScore.objects.get_or_create(user=request.user, category=category)
                user_score.perfect_score_count += 1
                user_score.save()
        context = {
            'category':category,
            'question': question,
            'question_num': question_num,
            'total_questions': total_questions,
            'correct': correct,
            'selected_choice': selected_choice,
            'correct_counts': correct_counts,
            }
        return render(request, 'answer.html', context)

    context = {
        'category':category,
        'question': question,
        'question_num': question_num,
        'total_questions': total_questions,
        }
    return render(request, 'question.html', context)

@login_required
def score_result(request, category, correct_counts):
    total_score = correct_counts*20
    
    context = {
        'category': category,
        'total_score':total_score
    }
    return render(request, 'score_result.html', context)
        
        

class Following_ListView(LoginRequiredMixin,generic.TemplateView):
    template_name = "following_list.html"    
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user_name = self.kwargs['individual_user']
        context['user_name'] = user_name
        individual_user = CustomUser.objects.get(username=user_name)
        context['individual_user'] = individual_user
        following_data = UserFollow.objects.filter(user=individual_user)
        if following_data:
            context['following_users'] = following_data
        else:
            context['following_users'] = None
            
        
        return context
    
class Followers_ListView(LoginRequiredMixin,generic.TemplateView):
    template_name = "followers_list.html" 
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user_name = self.kwargs['individual_user']
        context['user_name'] = user_name
        individual_user = CustomUser.objects.get(username=user_name)
        context['individual_user'] = individual_user
        followed_data = UserFollow.objects.filter(followed_user=individual_user)
        if followed_data:
            context['followed_users'] = followed_data
        else:
            context['followed_users'] = None
        
        return context

    
class User_SearchView(LoginRequiredMixin,generic.TemplateView):
    template_name = "user_search.html" 
    
    def get(self, request, *args, **kwargs):
        self.keyword = request.GET.get('keyword', '')
        if self.keyword:
            exclusion_list = set([' ', '　'])
            query_list = [word for word in self.keyword if word not in exclusion_list]  # Convert to lowercase
            query = reduce(lambda x, y: x | Q(username__icontains=y), query_list, Q())
            print(query)
            self.users = CustomUser.objects.filter(query)
        else:
            self.users = None
        return super().get(request, *args, **kwargs)
        
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['keyword'] = self.keyword
        if self.users != None:
            profiles = Profile.objects.filter(user__in=self.users).exclude(user=self.request.user)
            context['profiles'] = profiles
        else:
            context['profiles'] = None
        return context


class ProfileView(LoginRequiredMixin, generic.TemplateView):
    template_name = 'profile.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # プロフィールを取得または作成
        profile, created = Profile.objects.get_or_create(user=user)
        context['profile'] = profile
        
        #投稿数取得
        post = Post.objects.filter(user=user).count()
        context['post_count'] = post
        
        #総合スコア取得、％取得
        total_score, created = Total_score.objects.get_or_create(user=user)
        context['total_score'] = total_score.total_score
        context['percent'] = total_score.percent
        

        # フォローしている人数とフォロワーの人数を取得
        following = UserFollow.objects.filter(user=user)
        followers = UserFollow.objects.filter(followed_user=user)
        context['following'] = following
        context['followers'] = followers
        
        # 上位10名のユーザーを取得（total_scoreの降順で並べ替え）
        score_top_users = Total_score.objects.order_by('-total_score')[:10]
        
        # スコアごとの順位を計算
        ranking = []
        current_rank = 1
        previous_score = None
        for user in score_top_users:
            if user.total_score != previous_score:
                current_rank = len(ranking) + 1
                
            ranking.append((current_rank, user))
            previous_score = user.total_score
            if user.user == self.request.user:
                context['score_rank'] = current_rank
                break
           
        
                
        date_now =  timezone.localtime(timezone.now()).date()
        date_yesterday = date_now - timedelta(days=1)
        date_two_days_ago = date_now - timedelta(days=2)
        
         # 今日、昨日、一昨日の日付でフィルタリング　
        limit_users = Daily_score.objects.filter(date__in=[date_now, date_yesterday, date_two_days_ago])
        
       # フィルタ結果のユーザーを取得
        limit_user_ids = limit_users.values_list('user', flat=True).distinct()
        
        # 上位10名のユーザーを取得（percentの降順で並べ替え）最近チェックした日付けが一昨日よりも昔だと、表示されない
        percent_top_users = Total_score.objects.filter(user__in=limit_user_ids).order_by('-percent')[:10]
        
        # スコアごとの順位を計算
        percent_ranking = []
        percent_current_rank = 1
        previous_percent = None
        
        for user in percent_top_users:
            if user.percent != previous_percent:
                percent_current_rank = len(percent_ranking) + 1
                
            percent_ranking.append((percent_current_rank, user))
            previous_percent = user.percent
            if user.user == self.request.user:
                context['percent_rank'] = percent_current_rank
                break
        return context
    
    
class Profile_IndividualView(LoginRequiredMixin, generic.TemplateView):
    template_name = 'profile.html'
    
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user_name = self.kwargs['other']
        other_user = CustomUser.objects.get(username=user_name)
        
        
        # プロフィールを取得または作成
        profile, created = Profile.objects.get_or_create(user=other_user)
        context['profile'] = profile
        
        #投稿数取得
        post = Post.objects.filter(user=other_user).count()
        context['post_count'] = post
        
        #総合スコア取得、％取得
        total_score, created = Total_score.objects.get_or_create(user=other_user)
        context['total_score'] = total_score.total_score if total_score.total_score else 0
        context['percent'] = total_score.percent if total_score.percent else 0
        

        # フォローしている人数とフォロワーの人数を取得
        following = UserFollow.objects.filter(user=other_user)
        followers = UserFollow.objects.filter(followed_user=other_user)
        context['following'] = following
        context['followers'] = followers
        
        follower_array = []
        followers = UserFollow.objects.filter(followed_user=other_user)
        for follower in followers:
            follower_array.append(follower.user)
        context['followers_array'] = follower_array
        
        following_array = []
        followings = UserFollow.objects.filter(user=other_user)
        for following in followings:
            following_array.append(following.followed_user)
        context['following_array'] = following_array
            
            
        
        # 上位10名のユーザーを取得（total_scoreの降順で並べ替え）
        score_top_users = Total_score.objects.order_by('-total_score')[:10]
        
        # スコアごとの順位を計算
        ranking = []
        current_rank = 1
        previous_score = None
        for user in score_top_users:
            if user.total_score != previous_score:
                current_rank = len(ranking) + 1
                
            ranking.append((current_rank, user))
            previous_score = user.total_score
            if user.user == other_user:
                context['score_rank'] = current_rank
                break
           
        
                
        date_now =  timezone.localtime(timezone.now()).date()
        date_yesterday = date_now - timedelta(days=1)
        date_two_days_ago = date_now - timedelta(days=2)
        
         # 今日、昨日、一昨日の日付でフィルタリング　
        limit_users = Daily_score.objects.filter(date__in=[date_now, date_yesterday, date_two_days_ago])
        
       # フィルタ結果のユーザーを取得
        limit_user_ids = limit_users.values_list('user', flat=True).distinct()
        
        # 上位10名のユーザーを取得（percentの降順で並べ替え）最近チェックした日付けが一昨日よりも昔だと、表示されない
        percent_top_users = Total_score.objects.filter(user__in=limit_user_ids).order_by('-percent')[:10]
        
        # スコアごとの順位を計算
        percent_ranking = []
        percent_current_rank = 1
        previous_percent = None
        
        for user in percent_top_users:
            if user.percent != previous_percent:
                percent_current_rank = len(percent_ranking) + 1
                
            percent_ranking.append((percent_current_rank, user))
            previous_percent = user.percent
            if user.user == other_user:
                context['percent_rank'] = percent_current_rank
                break
        return context

    
class Profile_SettingView(LoginRequiredMixin,generic.UpdateView):
    model = Profile
    template_name = "profile_setting.html"
    form_class = ProfileForm
    
    def get_success_url(self):
        return reverse_lazy('eco_earth:profile')
    
    def form_valid(self,form):
        messages.success(self.request,'変更しました。')
        response = super().form_valid(form)
        form.instance.user.save()  # CustomUserモデルの変更を保存
        return response
    
    def form_invalid(self,form):
        messages.error(self.request,"変更できませんでした。")
        return super().form_invalid(form)
    
class RankingView(LoginRequiredMixin,generic.TemplateView):
    template_name = "eco_ranking.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # 上位10名のユーザーを取得（total_scoreの降順で並べ替え）
        top_users = Total_score.objects.order_by('-total_score')[:10]
        
        
        # スコアごとの順位を計算
        ranking = []
        current_rank = 1
        previous_score = None
        for user in top_users:
            profile,created = Profile.objects.get_or_create(user=user.user)
            if user.total_score != previous_score:
                current_rank = len(ranking) + 1
                
            ranking.append((current_rank, user, profile))
            previous_score = user.total_score
        
        context['ranking'] = ranking
        
        
        
        return context

class Ranking_PercentView(LoginRequiredMixin,generic.TemplateView):
    template_name = "eco_ranking_percent.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        date_now =  timezone.localtime(timezone.now()).date()
        date_yesterday = date_now - timedelta(days=1)
        date_two_days_ago = date_now - timedelta(days=2)
        
         # 今日、昨日、一昨日の日付でフィルタリング　
        limit_users = Daily_score.objects.filter(date__in=[date_now, date_yesterday, date_two_days_ago])
        
       # フィルタ結果のユーザーを取得
        limit_user_ids = limit_users.values_list('user', flat=True).distinct()
        
        # 上位10名のユーザーを取得（percentの降順で並べ替え）最近チェックした日付けが一昨日よりも昔だと、表示されない
        top_users = Total_score.objects.filter(user__in=limit_user_ids).order_by('-percent')[:10]
        
        # スコアごとの順位を計算
        ranking = []
        current_rank = 1
        previous_percent = None
        
        for user in top_users:
            profile,created = Profile.objects.get_or_create(user=user.user)
            if user.percent != previous_percent:
                current_rank = len(ranking) + 1
                
            ranking.append((current_rank,user,profile))
            previous_percent = user.percent
        
        context['ranking'] = ranking
        
        return context
    
class Eco_Earth_View(LoginRequiredMixin,generic.TemplateView):
    template_name = "earth.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        date_now = timezone.localtime(timezone.now())
        date = date_now.date()
        context['date_now'] = date
        user = self.request.user
        if user.is_authenticated:
            # latest_daily_score = Daily_score.objects.filter(user=user).order_by('-date').first()
            old_daily_score = Daily_score.objects.filter(user=user).order_by('date').first()
            total_score, created = Total_score.objects.get_or_create(user=self.request.user)
            context['total_score'] = total_score.total_score if total_score else 0
            percent_score = total_score.percent if total_score.percent else 0
            if date and old_daily_score:
                # latest_date = latest_daily_score.date
                old_date = old_daily_score.date
                date_diff = (date - old_date).days
                context['date_diff'] = date_diff+1
                perfect_score = (date_diff+1)*100
                context['perfect_score'] = perfect_score
                percent_score = round((total_score.total_score / perfect_score)*100,1)
                context['percent_score'] = percent_score
                total_score.percent = percent_score
                total_score.save()
            else:
                context['date_diff'] = 0
                percent_score = 0
                context['perfect_score'] = percent_score
                total_score.percent = percent_score
                total_score.save()
        if percent_score == 100:
            context['model_path'] = '/static/assets/models/earth_100.glb'
        elif percent_score >= 90 and percent_score < 100:
            context['model_path'] = '/static/assets/models/earth_90_100.glb'
        elif percent_score >= 80 and percent_score < 90:
            context['model_path'] = '/static/assets/models/earth_90_80.glb'
        elif percent_score >= 70 and percent_score < 80:
            context['model_path'] = '/static/assets/models/earth_80_70.glb'
        elif percent_score >= 60 and percent_score < 70:
            context['model_path'] = '/static/assets/models/earth_70_60.glb'
        elif percent_score >= 50 and percent_score < 60:
            context['model_path'] = '/static/assets/models/earth_60_50.glb'
        elif percent_score >= 40 and percent_score < 50:
            context['model_path'] = '/static/assets/models/earth_50_40.glb'
        elif percent_score >= 30 and percent_score < 40:
            context['model_path'] = '/static/assets/models/earth_40_30.glb'
        elif percent_score >= 20 and percent_score < 30:
            context['model_path'] = '/static/assets/models/earth_30_20.glb'
        elif percent_score >= 10 and percent_score < 20:
            context['model_path'] = '/static/assets/models/earth_20_10.glb'
        elif percent_score >= 1 and percent_score < 10:
            context['model_path'] = '/static/assets/models/earth_10_1.glb'
        elif percent_score == 0 :
            context['model_path'] = '/static/assets/models/earth_0.glb'
                     
        return context
    
class Eco_Earth_IndividualView(LoginRequiredMixin,generic.TemplateView):
    template_name = "individual_earth.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user_name = self.kwargs['other']
        other_user = CustomUser.objects.get(username=user_name)
        context['other_user'] = other_user
        date_now = timezone.localtime(timezone.now())
        date = date_now.date()
        context['date_now'] = date
        total_score, created = Total_score.objects.get_or_create(user=other_user)
        today_daily_score = Daily_score.objects.filter(user=other_user).filter(date=date).first()
        
        if today_daily_score:
            old_daily_score = Daily_score.objects.filter(user=other_user).order_by('date').first()
            old_date = old_daily_score.date
            date_diff = (date - old_date).days
            context['date_diff'] = date_diff
            perfect_score = (date_diff+1)*100
            context['perfect_score'] = perfect_score
            context['total_score'] = total_score.total_score if total_score.total_score else 0
            percent_score = total_score.percent if total_score.percent else 0
            context['percent_score'] = percent_score
            
        else:
            old_daily_score = Daily_score.objects.filter(user=other_user).order_by('date').first()
            if old_daily_score:
                old_date = old_daily_score.date 
                latest_daily_score = Daily_score.objects.filter(user=other_user).order_by('-date').first()
                latest_date = latest_daily_score.date 
                date_diff = (latest_date - old_date).days
                context['date_diff'] = date_diff
                perfect_score = (date_diff+1)*100
                
                    
            else:
                perfect_score = 100
                context['date_diff'] = 1
                
            context['perfect_score'] = perfect_score
            context['total_score'] = total_score.total_score if total_score.total_score else 0
            percent_score = total_score.percent if total_score.percent else 0
            context['percent_score'] = percent_score
          
            
        if percent_score == 100:
            context['model_path'] = '/static/assets/models/earth_100.glb'
        elif percent_score >= 90 and percent_score < 100:
            context['model_path'] = '/static/assets/models/earth_90_100.glb'
        elif percent_score >= 80 and percent_score < 90:
            context['model_path'] = '/static/assets/models/earth_90_80.glb'
        elif percent_score >= 70 and percent_score < 80:
            context['model_path'] = '/static/assets/models/earth_80_70.glb'
        elif percent_score >= 60 and percent_score < 70:
            context['model_path'] = '/static/assets/models/earth_70_60.glb'
        elif percent_score >= 50 and percent_score < 60:
            context['model_path'] = '/static/assets/models/earth_60_50.glb'
        elif percent_score >= 40 and percent_score < 50:
            context['model_path'] = '/static/assets/models/earth_50_40.glb'
        elif percent_score >= 30 and percent_score < 40:
            context['model_path'] = '/static/assets/models/earth_40_30.glb'
        elif percent_score >= 20 and percent_score < 30:
            context['model_path'] = '/static/assets/models/earth_30_20.glb'
        elif percent_score >= 10 and percent_score < 20:
            context['model_path'] = '/static/assets/models/earth_20_10.glb'
        elif percent_score >= 1 and percent_score < 10:
            context['model_path'] = '/static/assets/models/earth_10_1.glb'
        elif percent_score == 0 :
            context['model_path'] = '/static/assets/models/earth_0.glb'
                     
        return context

    
class All_Eco_Earth_View(LoginRequiredMixin,generic.TemplateView):
    template_name = "all_earth.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # 合計値とオブジェクトの数を取得
        total_percent_data = Total_score.objects.aggregate(
            percent_sum=Sum('percent'),
            count=Count('id')
        )
        
        # 合計値と総数を使って平均を計算
        total_percent_sum = total_percent_data['percent_sum'] or 0
        total_count = total_percent_data['count'] or 1  # データがない場合のゼロ除算を防ぐために1をデフォルト値として設定
        
        average_percent = round(total_percent_sum / total_count,1)
        
        # コンテキストに追加
        context['all_user_percent'] = average_percent
        
        if average_percent == 100:
            context['model_path'] = '/static/assets/models/earth_100.glb'
        elif average_percent >= 90 and average_percent < 100:
            context['model_path'] = '/static/assets/models/earth_90_100.glb'
        elif average_percent >= 80 and average_percent < 90:
            context['model_path'] = '/static/assets/models/earth_90_80.glb'
        elif average_percent >= 70 and average_percent < 80:
            context['model_path'] = '/static/assets/models/earth_80_70.glb'
        elif average_percent >= 60 and average_percent < 70:
            context['model_path'] = '/static/assets/models/earth_70_60.glb'
        elif average_percent >= 50 and average_percent < 60:
            context['model_path'] = '/static/assets/models/earth_60_50.glb'
        elif average_percent >= 40 and average_percent < 50:
            context['model_path'] = '/static/assets/models/earth_50_40.glb'
        elif average_percent >= 30 and average_percent < 40:
            context['model_path'] = '/static/assets/models/earth_40_30.glb'
        elif average_percent >= 20 and average_percent < 30:
            context['model_path'] = '/static/assets/models/earth_30_20.glb'
        elif average_percent >= 10 and average_percent < 20:
            context['model_path'] = '/static/assets/models/earth_20_10.glb'
        elif average_percent >= 1 and average_percent < 10:
            context['model_path'] = '/static/assets/models/earth_10_1.glb'
        elif average_percent == 0 :
            context['model_path'] = '/static/assets/models/earth_0.glb'
                     
        return context


class Eco_Check_View(LoginRequiredMixin, FormView):
    template_name = "check.html"
    form_class = CheckItemForm
    success_url = reverse_lazy('eco_earth:index')
    
    # def get_context_data(self, **kwargs):
    #     context = super().get_context_data(**kwargs)
    #     daily_scores = Daily_score.objects.filter(user=self.request.user)
    #     context['daily_scores'] = daily_scores
    #     daily_scores_count = daily_scores.count()  # オブジェクト数を追加
    #     context['daily_scores_count'] = daily_scores_count
    #     total_score, created = Total_score.objects.get_or_create(user=self.request.user)
    #     context['total_score'] = total_score.total_score if total_score else 0
    #     if daily_scores_count > 0:
    #         score_percent = round((total_score.total_score / (daily_scores_count * 100)) * 100, 2)
    #     else:
    #         score_percent = 0
    #     context["date"] = timezone.now().date()
    #     context['score_percent'] = score_percent
    #     return context
    

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        user = self.request.user
        check_items = form.cleaned_data['check_items']
        
        # 全ての CheckItem を取得
        all_items = CheckItem.objects.all()

        # チェックされていない項目を特定
        not_checked_items = all_items.difference(check_items)

        # Daily_score に保存
        daily_score_value = sum(item.weight for item in check_items)
        Daily_score.objects.create(
            user=user,
            daily_score=daily_score_value,
            date=timezone.now()
        )

        # Total_score を更新
        total__score, created = Total_score.objects.get_or_create(user=user)
        total_daily_scores = Daily_score.objects.filter(user=user).aggregate(total=Sum('daily_score'))['total']
        total__score.total_score = total_daily_scores
        latest_daily_score = Daily_score.objects.filter(user=user).order_by('-date').first()
        old_daily_score = Daily_score.objects.filter(user=user).order_by('date').first()
        if latest_daily_score and old_daily_score:
                latest_date = latest_daily_score.date
                old_date = old_daily_score.date
                date_diff = (latest_date - old_date).days
                perfect_score = (date_diff+1)*100
                percent_score = round((total_daily_scores / perfect_score)*100,1)
                total__score.percent = percent_score
        else:
            percent_score = round((total_daily_scores / 100)*100,1)
            total__score.percent = percent_score
                
        total__score.save()

        # Checked_item に保存
        for item in check_items:
            Checked_item.objects.create(
                user=user,
                checked_item=item,
                not_checked_item=None,  # ここで not_checked_item を None にして保存
                date=timezone.now()
            )

        for item in not_checked_items:
            Checked_item.objects.create(
                user=user,
                checked_item=None,  # ここで checked_item を None にして保存
                not_checked_item=item,
                date=timezone.now()
            )

        messages.success(self.request, '記録しました。')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, '記録できませんでした。')
        return super().form_invalid(form)
    
class Eco_Earth_Post_Follow(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = "post.html"
    context_object_name = 'post'
    paginate_by = 5
    
    def get_queryset(self):
        user = self.request.user
        following_users = UserFollow.objects.filter(user=user)
        following_array = []
        for following_user in following_users:
            following_array.append(following_user.followed_user) 
        
        post = Post.objects.filter(user__in=following_array).order_by('-created_at')
        keyword = self.request.GET.get('keyword')
        if keyword:
            exclusion_list = set([' ', '　'])
            query_list = [word for word in keyword if word not in exclusion_list]
            query = reduce(and_, [Q(title__icontains=q) | Q(content__icontains=q) | Q(user__username__icontains=q) for q in query_list])
            post = post.filter(query)
        self.keyword = keyword  # インスタンス変数にキーワードを保存
        return post
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['keyword'] = self.keyword  # コンテキストにキーワードを追加
        return context

class Eco_Earth_Post_Follow_Like(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = "post.html"
    context_object_name = 'post'
    paginate_by = 5
    
    def get_queryset(self):
        user = self.request.user
        following_users = UserFollow.objects.filter(user=user)
        following_array = []
        for following_user in following_users:
            following_array.append(following_user.followed_user) 
        
        post = Post.objects.filter(user__in=following_array).annotate(like_count=Count('like')).order_by('-like_count', '-created_at')
        keyword = self.request.GET.get('keyword')
        if keyword:
            exclusion_list = set([' ', '　'])
            query_list = [word for word in keyword if word not in exclusion_list]
            query = reduce(and_, [Q(title__icontains=q) | Q(content__icontains=q) | Q(user__username__icontains=q) for q in query_list])
            post = post.filter(query)
        self.keyword = keyword  # インスタンス変数にキーワードを保存
        return post
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['keyword'] = self.keyword  # コンテキストにキーワードを追加
        return context



class Eco_Earth_Post_Private(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = "post.html"
    context_object_name = 'post'
    paginate_by = 5
    
    def get_queryset(self):
        post = Post.objects.filter(user=self.request.user).order_by('-created_at')
        keyword = self.request.GET.get('keyword')
        if keyword:
            exclusion_list = set([' ', '　'])
            query_list = [word for word in keyword if word not in exclusion_list]
            query = reduce(and_, [Q(title__icontains=q) | Q(content__icontains=q) | Q(user__username__icontains=q) for q in query_list])
            post = post.filter(query)
        self.keyword = keyword  # インスタンス変数にキーワードを保存
        return post
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['keyword'] = self.keyword  # コンテキストにキーワードを追加
        return context
    
class Eco_Earth_Post_Private_Like(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = "post.html"
    context_object_name = 'post'
    paginate_by = 5
    
    def get_queryset(self):
        post = Post.objects.filter(user=self.request.user).annotate(like_count=Count('like')).order_by('-like_count', '-created_at')
        keyword = self.request.GET.get('keyword')
        if keyword:
            exclusion_list = set([' ', '　'])
            query_list = [word for word in keyword if word not in exclusion_list]
            query = reduce(and_, [Q(title__icontains=q) | Q(content__icontains=q) | Q(user__username__icontains=q) for q in query_list])
            post = post.filter(query)
        self.keyword = keyword  # インスタンス変数にキーワードを保存
        return post
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['keyword'] = self.keyword  # コンテキストにキーワードを追加
        return context

class Eco_Earth_Post(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = "post.html"
    context_object_name = 'post'
    paginate_by = 5
    
    def get_queryset(self):
        post = Post.objects.order_by('-created_at')
        keyword = self.request.GET.get('keyword')
        if keyword:
            exclusion_list = set([' ', '　'])
            query_list = [word for word in keyword if word not in exclusion_list]
            query = reduce(and_, [Q(title__icontains=q) | Q(content__icontains=q)| Q(user__username__icontains=q) for q in query_list])
            post = post.filter(query)
        self.keyword = keyword  # インスタンス変数にキーワードを保存
        return post
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['keyword'] = self.keyword  # コンテキストにキーワードを追加
        return context    
            
    
class Eco_Earth_Post_Like(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = "post.html"
    context_object_name = 'post'
    paginate_by = 5
    
    def get_queryset(self):
        post = Post.objects.annotate(like_count=Count('like')).order_by('-like_count', '-created_at')
        keyword = self.request.GET.get('keyword')
        if keyword:
            exclusion_list = set([' ', '　'])
            query_list = [word for word in keyword if word not in exclusion_list]
            query = reduce(and_, [Q(title__icontains=q) | Q(content__icontains=q)| Q(user__username__icontains=q) for q in query_list])
            post = post.filter(query).order_by('-like_count', '-created_at')
        self.keyword = keyword  # インスタンス変数にキーワードを保存
        return post
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['keyword'] = self.keyword  # コンテキストにキーワードを追加
        return context

    
class Post_CategoryView(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = 'post.html'
    context_object_name = 'post'
    paginate_by = 5

    def get_queryset(self):
        category_name = self.kwargs['category']
        self.category =category_name
        category = Category.objects.get(name=category_name)
        queryset = super().get_queryset().filter(category=category).order_by('-created_at')
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category_value_from_url'] = self.category  # コンテキストにキーワードを追加
        return context
    

class Post_Like_CategoryView(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = 'post.html'
    context_object_name = 'post'
    paginate_by = 5

    def get_queryset(self):
        category_name = self.kwargs['category']
        self.category = category_name
        category = Category.objects.get(name=category_name)
        queryset = super().get_queryset().filter(category=category).annotate(like_count=Count('like')).order_by('-like_count', '-created_at')
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category_value_from_url'] = self.category  # コンテキストにキーワードを追加
        return context

class Post_Private_CategoryView(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = 'post.html'
    context_object_name = 'post'
    paginate_by = 5

    def get_queryset(self):
        category_name = self.kwargs['category']
        self.category = category_name
        category = Category.objects.get(name=category_name)
        queryset = super().get_queryset().filter(category=category).filter(user=self.request.user).order_by('-created_at')
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category_value_from_url'] = self.category
        return context

class Post_Private_Like_CategoryView(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = 'post.html'
    context_object_name = 'post'
    paginate_by = 5

    def get_queryset(self):
        category_name = self.kwargs['category']
        self.category = category_name
        category = Category.objects.get(name=category_name)
        queryset = super().get_queryset().annotate(like_count=Count('like')).order_by('-like_count', '-created_at').filter(category=category).filter(user=self.request.user)
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category_value_from_url'] = self.category
        return context
    
class Post_Follow_CategoryView(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = 'post.html'
    context_object_name = 'post'
    paginate_by = 5

    def get_queryset(self):
        category_name = self.kwargs['category']
        self.category = category_name
        category = Category.objects.get(name=category_name)
        user = self.request.user
        following_users = UserFollow.objects.filter(user=user)
        following_array = []
        for following_user in following_users:
            following_array.append(following_user.followed_user) 
        
        queryset = super().get_queryset().filter(category=category).filter(user__in=following_array).order_by('-created_at')
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category_value_from_url'] = self.category
        return context

class Post_Follow_Like_CategoryView(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = 'post.html'
    context_object_name = 'post'
    paginate_by = 5

    def get_queryset(self):
        category_name = self.kwargs['category']
        self.category = category_name
        category = Category.objects.get(name=category_name)
        user = self.request.user
        following_users = UserFollow.objects.filter(user=user)
        following_array = []
        for following_user in following_users:
            following_array.append(following_user.followed_user)
        queryset = super().get_queryset().annotate(like_count=Count('like')).order_by('-like_count', '-created_at').filter(category=category).filter(user__in=following_array)
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category_value_from_url'] = self.category
        return context

    
class Post_Individual_CategoryView(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = 'post.html'
    context_object_name = 'post'
    paginate_by = 5

    def get_queryset(self):
        category_name = self.kwargs['category']
        self.category = category_name
        user_name = self.kwargs['user']
        user = CustomUser.objects.get(username=user_name)
        self.user_name = user_name  # インスタンス変数にキーワードを保存
        category = Category.objects.get(name=category_name)
        queryset = super().get_queryset().filter(category=category).filter(user=user).order_by('-created_at')
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user_name'] = self.user_name  # コンテキストにキーワードを追加
        context['category_value_from_url'] = self.category
        return context

class Post_Individual_Like_CategoryView(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = 'post.html'
    context_object_name = 'post'
    paginate_by = 5

    def get_queryset(self):
        category_name = self.kwargs['category']
        self.category = category_name
        user_name = self.kwargs['user']
        user = CustomUser.objects.get(username=user_name)
        self.user_name = user_name  # インスタンス変数にキーワードを保存
        category = Category.objects.get(name=category_name)
        queryset = super().get_queryset().filter(category=category).filter(user=user).annotate(like_count=Count('like')).order_by('-like_count', '-created_at')
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user_name'] = self.user_name  # コンテキストにキーワードを追加
        context['category_value_from_url'] = self.category
        return context

    
class Post_IndividualView(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = 'post.html'
    context_object_name = 'post'
    paginate_by = 5
    
    def get_queryset(self):
        user_name = self.kwargs['user']
        user = CustomUser.objects.get(username=user_name)
        queryset = super().get_queryset().filter(user=user).order_by('-created_at')
        self.user_name = user_name  # インスタンス変数にキーワードを保存
        keyword = self.request.GET.get('keyword')
        if keyword:
            exclusion_list = set([' ', '　'])
            query_list = [word for word in keyword if word not in exclusion_list]
            query = reduce(and_, [Q(title__icontains=q) | Q(content__icontains=q)| Q(user__username__icontains=q) for q in query_list])
            queryset = queryset.filter(query)
        self.keyword = keyword  # インスタンス変数にキーワードを保存
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user_name'] = self.user_name  # コンテキストにキーワードを追加
        context['keyword'] = self.keyword  # コンテキストにキーワードを追加
        return context

class Post_Like_IndividualView(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = 'post.html'
    context_object_name = 'post'
    paginate_by = 5
    
    def get_queryset(self):
        user_name = self.kwargs['user']
        user = CustomUser.objects.get(username=user_name)
        queryset = super().get_queryset().filter(user=user).annotate(like_count=Count('like')).order_by('-like_count', '-created_at')
        self.user_name = user_name  # インスタンス変数にキーワードを保存
        keyword = self.request.GET.get('keyword')
        if keyword:
            exclusion_list = set([' ', '　'])
            query_list = [word for word in keyword if word not in exclusion_list]
            query = reduce(and_, [Q(title__icontains=q) | Q(content__icontains=q)| Q(user__username__icontains=q) for q in query_list])
            queryset = queryset.filter(query)
        self.keyword = keyword  # インスタンス変数にキーワードを保存
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user_name'] = self.user_name  # コンテキストにキーワードを追加
        context['keyword'] = self.keyword  # コンテキストにキーワードを追加
        return context

        
class Post_FavoriteView(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = 'post.html'
    context_object_name = 'post'
    paginate_by = 5
    
    def get_queryset(self):
        queryset = super().get_queryset().filter(like=self.request.user).order_by('-created_at')
        keyword = self.request.GET.get('keyword')
        if keyword:
            exclusion_list = set([' ', '　'])
            query_list = [word for word in keyword if word not in exclusion_list]
            query = reduce(and_, [Q(title__icontains=q) | Q(content__icontains=q)| Q(user__username__icontains=q) for q in query_list])
            queryset = queryset.filter(query)
        self.keyword = keyword  # インスタンス変数にキーワードを保存
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['keyword'] = self.keyword  # コンテキストにキーワードを追加
        return context

class Post_Like_FavoriteView(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = 'post.html'
    context_object_name = 'post'
    paginate_by = 5
    
    def get_queryset(self):
        queryset = super().get_queryset().annotate(like_count=Count('like')).order_by('-like_count', '-created_at').filter(like=self.request.user)
        keyword = self.request.GET.get('keyword')
        if keyword:
            exclusion_list = set([' ', '　'])
            query_list = [word for word in keyword if word not in exclusion_list]
            query = reduce(and_, [Q(title__icontains=q) | Q(content__icontains=q)| Q(user__username__icontains=q) for q in query_list])
            queryset = queryset.filter(query)
        self.keyword = keyword  # インスタンス変数にキーワードを保存
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['keyword'] = self.keyword  # コンテキストにキーワードを追加
        return context

    
class Post_Favorite_CategoryView(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = 'post.html'
    context_object_name = 'post'
    paginate_by = 5

    def get_queryset(self):
        category_name = self.kwargs['category']
        self.category = category_name
        category = Category.objects.get(name=category_name)
        queryset = super().get_queryset().filter(category=category).filter(like=self.request.user).order_by('-created_at')
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category_value_from_url'] = self.category  # コンテキストにキーワードを追加
        return context

class Post_Favorite_Like_CategoryView(LoginRequiredMixin,generic.ListView):
    model = Post
    template_name = 'post.html'
    context_object_name = 'post'
    paginate_by = 5

    def get_queryset(self):
        category_name = self.kwargs['category']
        self.category = category_name
        category = Category.objects.get(name=category_name)
        queryset = super().get_queryset().annotate(like_count=Count('like')).order_by('-like_count', '-created_at').filter(category=category).filter(like=self.request.user)
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category_value_from_url'] = self.category  # コンテキストにキーワードを追加
        return context

        
    
        
class Post_Edit(LoginRequiredMixin,OnlyYouMixin,generic.UpdateView):
    model = Post
    template_name = "post_edit.html"
    form_class = CreateForm
    
    def get_success_url(self):
        return reverse_lazy('eco_earth:post')
    
    def form_valid(self,form):
        messages.success(self.request,'更新しました。')
        return super().form_valid(form)
    
    def form_invalid(self,form):
        messages.error(self.request,"更新できませんでした。")
        return super().form_invalid(form)
    
class Post_Like_Edit(LoginRequiredMixin,OnlyYouMixin,generic.UpdateView):
    model = Post
    template_name = "post_like_edit.html"
    form_class = CreateForm
    
    def get_success_url(self):
        return reverse_lazy('eco_earth:post_like')
    
    def form_valid(self,form):
        messages.success(self.request,'更新しました。')
        return super().form_valid(form)
    
    def form_invalid(self,form):
        messages.error(self.request,"更新できませんでした。")
        return super().form_invalid(form)
    
class Post_Private_Edit(LoginRequiredMixin,OnlyYouMixin,generic.UpdateView):
    model = Post
    template_name = "post_private_edit.html"
    form_class = CreateForm
    
    def get_success_url(self):
        return reverse_lazy('eco_earth:post_private')
    
    def form_valid(self,form):
        messages.success(self.request,'更新しました。')
        return super().form_valid(form)
    
    def form_invalid(self,form):
        messages.error(self.request,"更新できませんでした。")
        return super().form_invalid(form)
    
class Post_Private_Like_Edit(LoginRequiredMixin,OnlyYouMixin,generic.UpdateView):
    model = Post
    template_name = "post_private_like_edit.html"
    form_class = CreateForm
    
    def get_success_url(self):
        return reverse_lazy('eco_earth:post_private_like')
    
    def form_valid(self,form):
        messages.success(self.request,'更新しました。')
        return super().form_valid(form)
    
    def form_invalid(self,form):
        messages.error(self.request,"更新できませんでした。")
        return super().form_invalid(form)

class Post_Favorite_Edit(LoginRequiredMixin,OnlyYouMixin,generic.UpdateView):
    model = Post
    template_name = "post_favorite_edit.html"
    form_class = CreateForm
    
    def get_success_url(self):
        return reverse_lazy('eco_earth:favorite')
    
    def form_valid(self,form):
        messages.success(self.request,'更新しました。')
        return super().form_valid(form)
    
    def form_invalid(self,form):
        messages.error(self.request,"更新できませんでした。")
        return super().form_invalid(form)

class Post_Favorite_Like_Edit(LoginRequiredMixin,OnlyYouMixin,generic.UpdateView):
    model = Post
    template_name = "post_favorite_like_edit.html"
    form_class = CreateForm
    
    def get_success_url(self):
        return reverse_lazy('eco_earth:favorite_like')
    
    def form_valid(self,form):
        messages.success(self.request,'更新しました。')
        return super().form_valid(form)
    
    def form_invalid(self,form):
        messages.error(self.request,"更新できませんでした。")
        return super().form_invalid(form)


        
class Post_Create(LoginRequiredMixin,generic.CreateView):
    model = Post
    template_name = "post_create.html"
    form_class = CreateForm
    success_url = reverse_lazy('eco_earth:post')
    
    def form_valid(self,form):
        post = form.save(commit=False)
        post.user = self.request.user
        post.save()  
        messages.success(self.request,'投稿しました。')
        return super().form_valid(form)
    
    def form_invalid(self,form):
        messages.error(self.request,"投稿できませんでした。")
        return super().form_invalid(form)
    
class Post_Private_Create(LoginRequiredMixin,generic.CreateView):
    model = Post
    template_name = "post_private_create.html"
    form_class = CreateForm
    success_url = reverse_lazy('eco_earth:post_private')
    
    def form_valid(self,form):
        post = form.save(commit=False)
        post.user = self.request.user
        post.save()  
        messages.success(self.request,'投稿しました。')
        return super().form_valid(form)
    
    def form_invalid(self,form):
        messages.error(self.request,"投稿できませんでした。")
        return super().form_invalid(form)

class Post_Favorite_Create(LoginRequiredMixin,generic.CreateView):
    model = Post
    template_name = "post_favorite_create.html"
    form_class = CreateForm
    success_url = reverse_lazy('eco_earth:favorite')
    
    def form_valid(self,form):
        post = form.save(commit=False)
        post.user = self.request.user
        post.save()  
        messages.success(self.request,'投稿しました。')
        return super().form_valid(form)
    
    def form_invalid(self,form):
        messages.error(self.request,"投稿できませんでした。")
        return super().form_invalid(form)

class Post_Follow_Create(LoginRequiredMixin,generic.CreateView):
    model = Post
    template_name = "post_follow_create.html"
    form_class = CreateForm
    success_url = reverse_lazy('eco_earth:post_follow')
    
    def form_valid(self,form):
        post = form.save(commit=False)
        post.user = self.request.user
        post.save()  
        messages.success(self.request,'投稿しました。')
        return super().form_valid(form)
    
    def form_invalid(self,form):
        messages.error(self.request,"投稿できませんでした。")
        return super().form_invalid(form)

    
class Post_Individual_Create(LoginRequiredMixin,generic.CreateView):
    model = Post
    template_name = "post_individual_create.html"
    form_class = CreateForm
    
    def get_success_url(self):
        user_name = self.kwargs['user']
        return reverse_lazy('eco_earth:individual', kwargs={'user': user_name})
    
    def get_context_data(self, **kwargs):
        user_name = self.kwargs['user']
        self.user_name = user_name
        context = super().get_context_data(**kwargs)
        context['user_name'] = self.user_name  # コンテキストにキーワードを追加
        return context      
    
    def form_valid(self,form):
        post = form.save(commit=False)
        post.user = self.request.user
        post.save()  
        messages.success(self.request,'投稿しました。')
        return super().form_valid(form)
    
    def form_invalid(self,form):
        messages.error(self.request,"投稿できませんでした。")
        return super().form_invalid(form)



    
class Post_Delete(LoginRequiredMixin,OnlyYouMixin,generic.DeleteView):
    model = Post
    template_name = "post_delete.html"
    success_url = reverse_lazy('eco_earth:post')
    
    def delete(self,request,*args,**kwargs):
        messages.success(self.request,"投稿を削除しました。")
        return super().delete(request,*args,**kwargs)
    
class Post_Like_Delete(LoginRequiredMixin,OnlyYouMixin,generic.DeleteView):
    model = Post
    template_name = "post_like_delete.html"
    success_url = reverse_lazy('eco_earth:post_like')
    
    def delete(self,request,*args,**kwargs):
        messages.success(self.request,"投稿を削除しました。")
        return super().delete(request,*args,**kwargs)


class Post_Private_Delete(LoginRequiredMixin,OnlyYouMixin,generic.DeleteView):
    model = Post
    template_name = "post_private_delete.html"
    success_url = reverse_lazy('eco_earth:post_private')
    
    def delete(self,request,*args,**kwargs):
        messages.success(self.request,"投稿を削除しました。")
        return super().delete(request,*args,**kwargs)

class Post_Private_Like_Delete(LoginRequiredMixin,OnlyYouMixin,generic.DeleteView):
    model = Post
    template_name = "post_private_like_delete.html"
    success_url = reverse_lazy('eco_earth:post_private_like')
    
    def delete(self,request,*args,**kwargs):
        messages.success(self.request,"投稿を削除しました。")
        return super().delete(request,*args,**kwargs)

class Post_Favorite_Delete(LoginRequiredMixin,OnlyYouMixin,generic.DeleteView):
    model = Post
    template_name = "post_favorite_delete.html"
    success_url = reverse_lazy('eco_earth:favorite')
    
    def delete(self,request,*args,**kwargs):
        messages.success(self.request,"投稿を削除しました。")
        return super().delete(request,*args,**kwargs)

class Post_Favorite_Like_Delete(LoginRequiredMixin,OnlyYouMixin,generic.DeleteView):
    model = Post
    template_name = "post_favorite_like_delete.html"
    success_url = reverse_lazy('eco_earth:favorite_like')
    
    def delete(self,request,*args,**kwargs):
        messages.success(self.request,"投稿を削除しました。")
        return super().delete(request,*args,**kwargs)


    
def create_comment(request, pk):
    if request.method == 'POST':
        if request.user.is_authenticated:
            post = get_object_or_404(Post, pk=pk)
            # JSONデータからコメントのテキストを取得
            json_data = json.loads(request.body)
            text = json_data.get('text')
            if text:
                comment = Comment.objects.create(target=post, text=text,user=request.user)
                 # ユーザー情報を取得
                user_info = {
                    'username': request.user.username,
                    'id': request.user.id,
                    # 必要に応じて他のユーザー情報も追加することができます
                }
                return JsonResponse({'success': True, 'text': text, 'created_at': comment.created_at,'user':user_info})
            else:
                return JsonResponse({'success': False, 'error': 'Text field is empty'}, status=400)
        else:
            return JsonResponse({'success': False, 'error': 'Authentication required'}, status=401)
    else:
        return JsonResponse({'success': False, 'error': 'Method not allowed'}, status=405)
    
def get_post_comments(request, pk):
    # 特定の投稿に関連するコメントを取得
    post = get_object_or_404(Post, pk=pk)
    comments = post.comment_set.all().filter(parent_comment__isnull=True).select_related('user').values('text', 'created_at','user__username','user__id','id')  # 投稿に関連するコメントのテキスト、作成日時、ユーザー名を取得
    return JsonResponse(list(comments), safe=False)


def create_reply(request, pk):
    if request.method == 'POST':
        if request.user.is_authenticated:
            comment = get_object_or_404(Comment, pk=pk)
            # JSONデータからコメントのテキストを取得
            json_data = json.loads(request.body)
            text = json_data.get('text')
            if text:
                reply = Comment.objects.create(
                    text=f"@{comment.user.username} {text}",
                    user=request.user,
                    target=comment.target,  # 親コメントがコメントしている投稿
                    parent_comment= comment # 親コメントへの返信
                )
                 # ユーザー情報を取得
                user_info = {
                    'username': request.user.username,
                    'id': request.user.id,
                    # 必要に応じて他のユーザー情報も追加することができます
                }
     
                
                return JsonResponse({'success': True, 'text': text, 'created_at': reply.created_at,'user':user_info})
            else:
                return JsonResponse({'success': False, 'error': 'Text field is empty'}, status=400)
        else:
            return JsonResponse({'success': False, 'error': 'Authentication required'}, status=401)
    else:
        return JsonResponse({'success': False, 'error': 'Method not allowed'}, status=405)

def create_reply_reply(request, pk):
    if request.method == 'POST':
        if request.user.is_authenticated:
            comment = get_object_or_404(Comment, pk=pk)
            # JSONデータからコメントのテキストを取得
            json_data = json.loads(request.body)
            text = json_data.get('text')
            replyId = json_data.get('replyId')
            reply_comment = get_object_or_404(Comment, pk=replyId)
            if text:
                reply = Comment.objects.create(
                    text=f"@{reply_comment.user.username} {text}",
                    user=request.user,
                    target=comment.target,  # 親コメントがコメントしている投稿
                    parent_comment= comment # 親コメントへの返信
                )
                 # ユーザー情報を取得
                user_info = {
                    'username': request.user.username,
                    'id': request.user.id,
                    # 必要に応じて他のユーザー情報も追加することができます
                }
                
                return JsonResponse({'success': True, 'text': text, 'created_at': reply.created_at,'user':user_info})
            else:
                return JsonResponse({'success': False, 'error': 'Text field is empty'}, status=400)
        else:
            return JsonResponse({'success': False, 'error': 'Authentication required'}, status=401)
    else:
        return JsonResponse({'success': False, 'error': 'Method not allowed'}, status=405)


def get_reply_comments(request, pk):
    # 特定のコメントに関連する返信コメントを取得
    comment = get_object_or_404(Comment, pk=pk)
    reply_comments = comment.replies.all().select_related('user').values('text', 'created_at','user__username','user__id','id')  # 特定のコメントに関連するコメントのテキスト、作成日時、ユーザー名を取得
    return JsonResponse(list(reply_comments),safe=False)

def like_reply_ex(request, pk):
    if request.method == 'POST':
        try:
            comment = Comment.objects.get(pk=pk)
            like_count = comment.likes.count()
            user = request.user
            if user in comment.likes.all():
                liked = True
            else:
                liked = False
            
            return JsonResponse({'liked': liked, 'like_count': like_count})
        except Comment.DoesNotExist:
            return JsonResponse({'error': 'Comment not found'}, status=404)
    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)

def like_reply(request, pk):
    if request.method == 'POST':
        try:
            comment = Comment.objects.get(pk=pk)
            user = request.user
            if user in comment.likes.all():
                comment.likes.remove(user)
                liked = False
            else:
                comment.likes.add(user)
                liked = True
            
            return JsonResponse({'liked': liked, 'like_count': comment.likes.count()})
        except Comment.DoesNotExist:
            return JsonResponse({'error': 'Comment not found'}, status=404)
    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)
    
def edit_comment(request, pk):
    if request.method == 'POST':
        json_data = json.loads(request.body)
        edited_text = json_data.get('text')
        edited_time = json_data.get('created_at')
        if edited_text is None:
            edited_text = ''
        if edited_text.strip() == '':
            return JsonResponse({'error': 'Edited text is empty'}, status=400)

        # コメントを更新する処理を記述
        try:
            comment = Comment.objects.get(pk=pk)
            comment.text = edited_text
            comment.created_at = edited_time
            comment.save()
            user_info = {
                    'username': request.user.username,
                    'id': request.user.id,
                    # 必要に応じて他のユーザー情報も追加することができます
                }
            return JsonResponse({'success': True,'text': comment.text, 'created_at': comment.created_at,'user':user_info})
        except Comment.DoesNotExist:
            return JsonResponse({'error': 'Comment not found'}, status=404)
    else:
        # POSTリクエスト以外の場合、エラーを返す
        return JsonResponse({'error': 'Invalid request method'}, status=405)
    
def edit_reply(request, pk):
    if request.method == 'POST':
        json_data = json.loads(request.body)
        edited_text = json_data.get('text')
        edited_time = json_data.get('created_at')
        if edited_text is None:
            edited_text = ''
        if edited_text.strip() == '':
            return JsonResponse({'error': 'Edited text is empty'}, status=400)

        # コメントを更新する処理を記述
        try:
            comment = Comment.objects.get(pk=pk)
            comment.text = edited_text
            comment.created_at = edited_time
            comment.save()
            user_info = {
                    'username': request.user.username,
                    'id': request.user.id,
                    # 必要に応じて他のユーザー情報も追加することができます
                }
            return JsonResponse({'success': True,'text': comment.text, 'created_at': comment.created_at,'user':user_info})
        except Comment.DoesNotExist:
            return JsonResponse({'error': 'Comment not found'}, status=404)
    else:
        # POSTリクエスト以外の場合、エラーを返す
        return JsonResponse({'error': 'Invalid request method'}, status=405)



    
def delete_comment(request, pk):
    if request.method == 'POST':
        try:
            comment = Comment.objects.get(pk=pk)
            comment.delete()
            return JsonResponse({'success': True})
        except Comment.DoesNotExist:
            return JsonResponse({'error': 'Comment not found'}, status=404)
    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)
    

def delete_reply(request, pk):
    if request.method == 'POST':
        try:
            comment = Comment.objects.get(pk=pk)
            comment.delete()
            return JsonResponse({'success': True})
        except Comment.DoesNotExist:
            return JsonResponse({'error': 'Comment not found'}, status=404)
    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)
    

def like_post(request, pk):
    post = get_object_or_404(Post, pk=pk)
    user = request.user

    liked = False

    if user.is_authenticated:
        if user in post.like.all():
            post.like.remove(user)
        else:
            post.like.add(user)
            liked = True

    return JsonResponse({'liked': liked, 'like_count': post.like.count()})

def get_more_content(request, pk):
    post = get_object_or_404(Post, pk=pk)
    data = {'content': post.content}
    return JsonResponse(data)

def like_comment(request, pk):
    if request.method == 'POST':
        try:
            comment = Comment.objects.get(pk=pk)
            user = request.user
            if user in comment.likes.all():
                comment.likes.remove(user)
                liked = False
            else:
                comment.likes.add(user)
                liked = True
            
            return JsonResponse({'liked': liked, 'like_count': comment.likes.count()})
        except Comment.DoesNotExist:
            return JsonResponse({'error': 'Comment not found'}, status=404)
    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)
    
# html内にコメントに対するいいねボタン記載する為のdef
def like_comment_ex(request, pk):
    if request.method == 'POST':
        try:
            comment = Comment.objects.get(pk=pk)
            comment_to_replies_count = comment.replies.all().filter(parent_comment__isnull=False).count()
            like_count = comment.likes.count()
            user = request.user
            if user in comment.likes.all():
                liked = True
            else:
                liked = False
            
            return JsonResponse({'liked': liked, 'like_count': like_count,'reply_count':comment_to_replies_count})
        except Comment.DoesNotExist:
            return JsonResponse({'error': 'Comment not found'}, status=404)
    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)
    
@login_required
def follow_user(request, user_id):
    user_to_follow = get_object_or_404(CustomUser, id=user_id)
    UserFollow.objects.get_or_create(user=request.user, followed_user=user_to_follow)
    return redirect('profile', other=user_to_follow.username)

@login_required
def unfollow_user(request, user_id):
    user_to_unfollow = get_object_or_404(CustomUser, id=user_id)
    follow_relation = UserFollow.objects.filter(user=request.user, followed_user=user_to_unfollow)
    if follow_relation.exists():
        follow_relation.delete()
    return redirect('profile', other=user_to_unfollow.username)

class ToggleFollowView(View):
    def post(self, request, user_id, *args, **kwargs):
        current_user = self.request.user
        other_user = CustomUser.objects.get(id=user_id)
        
        if UserFollow.objects.filter(user=current_user, followed_user=other_user).exists():
            UserFollow.objects.filter(user=current_user, followed_user=other_user).delete()
            is_following = False
        else:
            UserFollow.objects.create(user=current_user, followed_user=other_user)
            is_following = True
        
        following_count = UserFollow.objects.filter(user=other_user).count()
        followers_count = UserFollow.objects.filter(followed_user=other_user).count()
        
        return JsonResponse({
            'status': is_following,
            'following_count': following_count,
            'followers_count': followers_count
        })

def report_post(request,pk):
    post = get_object_or_404(Post, pk=pk)
    user = request.user
    delete = False
    judge = False
    if user.is_authenticated:
        if not user in post.report.all():
            post.report.add(user)
            judge = True
        
    if post.report.count() >= 5:
        post.delete()
        delete = True
        
    
    
    return JsonResponse({'delete': delete,'judge':judge})

# postのlikeしたユーザー一覧
@login_required
def like_user_list(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    like_users = post.like.all()
    profiles = Profile.objects.filter(user__in=like_users).all()
    return render(request, 'like_users.html', {'post': post, 'profiles': profiles})


# postのlikeしたユーザー一覧
@login_required
def Comment_like_user_list(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id)
    like_users = comment.likes.all()
    profiles = Profile.objects.filter(user__in=like_users).all()
    return render(request, 'comment_like_users.html', {'comment': comment, 'profiles': profiles})