from django.contrib import admin

from .models import Assessment, Attempt, Question, Option, QuestionConcept


class OptionInline(admin.TabularInline):
    model = Option
    extra = 2


class QuestionConceptInline(admin.TabularInline):
    model = QuestionConcept
    extra = 1


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "assessment", "question_type", "marks")
    inlines = [OptionInline, QuestionConceptInline]


admin.site.register(Assessment)
admin.site.register(Attempt)
