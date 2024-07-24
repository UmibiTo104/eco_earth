from django.contrib import admin
from .models import Post,Category,Question,UserCategoryScore

admin.site.register(Post)
admin.site.register(Category)


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('category','question_text','choice_a', 'choice_b', 'choice_c', 'choice_d', 'correct_choice')
    search_fields = ('question_text', 'category')
    fields = ('category', 'question_text', 'choice_a', 'choice_b', 'choice_c', 'choice_d', 'correct_choice', 'explanation')

@admin.register(UserCategoryScore)
class UserCategoryScoreAdmin(admin.ModelAdmin):
    list_display = ('user', 'category', 'perfect_score_count')
    search_fields = ('user__username', 'category')