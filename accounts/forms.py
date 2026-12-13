from django.contrib.auth.forms import UserCreationForm

from .models import User


class StudentRegisterForm(UserCreationForm):
    """Public sign-up always creates a student. Teachers are created by an admin."""

    class Meta:
        model = User
        fields = ("username", "email")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.STUDENT
        if commit:
            user.save()
        return user
