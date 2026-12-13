from django.urls import path

from . import views

urlpatterns = [
    path("<int:pk>/take/", views.take, name="take_assessment"),
    path("attempt/<int:pk>/", views.result, name="attempt_result"),
]
