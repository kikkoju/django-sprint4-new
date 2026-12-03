from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import UserEditForm


@login_required(login_url='login')
def edit_profile(request):
    if request.method == 'POST':
        form = UserEditForm(request.POST, instance=request.user)
        if form.is_valid():
            user = form.save()
            return redirect('blog:profile', username=user.username)
    else:
        form = UserEditForm(instance=request.user)

    return render(
        request,
        'blog/user.html',
        {'form': form},
    )
