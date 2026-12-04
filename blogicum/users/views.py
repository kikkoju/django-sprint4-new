from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import UserEditForm


@login_required(login_url='login')
def edit_profile(request):
    form = UserEditForm(request.POST or None, instance=request.user)
    if form.is_valid():
        user = form.save()
        return redirect('blog:profile', username=user.username)

    return render(
        request,
        'blog/user.html',
        {'form': form},
    )
