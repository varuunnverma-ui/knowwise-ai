from django.contrib import admin

from .models import Concept, LearningResource, MisconceptionRule, Subject, Topic


class RuleInline(admin.TabularInline):
    model = MisconceptionRule
    extra = 1


class ResourceInline(admin.StackedInline):
    model = LearningResource
    extra = 1


@admin.register(Concept)
class ConceptAdmin(admin.ModelAdmin):
    list_display = ("name", "topic")
    inlines = [RuleInline, ResourceInline]


admin.site.register(Subject)
admin.site.register(Topic)
