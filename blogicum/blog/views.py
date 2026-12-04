from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import (
    LoginRequiredMixin,
    UserPassesTestMixin,
)
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.generic import DeleteView, ListView, UpdateView

from .constants import POSTS_BY_PAGE
from .forms import CommentForm, PostForm
from .models import Category, Comment, Post


@login_required
def add_comment(request, post_id):
    post = get_object_or_404(published_posts(Post.objects), pk=post_id)
    form = CommentForm(request.POST)

    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
        return redirect('blog:post_detail', post_id=post_id)

    return render(
        request,
        'blog/detail.html',
        {
            'post': post,
            'form': form,
            'comments': post.comment_set.all(),
        },
    )


def published_posts(objects):
    return objects.filter(
        pub_date__lte=timezone.now(),
        is_published=True,
        category__is_published=True,
    ).annotate(
        comment_count=Count('comment')
    ).order_by('-pub_date',)


def post_detail(request, post_id):
    template = 'blog/detail.html'
    form = CommentForm()
    post = get_object_or_404(
        Post.objects.select_related(
            'author', 'category', 'location'
        ), id=post_id,
    )
    is_public = (
        post.is_published
        and post.pub_date <= timezone.now()
        and post.category is not None
        and post.category.is_published
    )

    if not is_public and (
        not request.user.is_authenticated
        or post.author_id != request.user.pk
    ):
        raise Http404

    context = {
        'post': post,
        'form': form,
        'comments': post.comment_set.select_related('author'),
    }
    return render(request, template, context)


def category_posts(request, category_slug):
    template = 'blog/category.html'

    category = get_object_or_404(
        Category,
        slug=category_slug,
        is_published=True,
    )

    post_list = published_posts(
        category.posts.select_related(
            'author', 'category', 'location'
        )
    )

    page_obj = Paginator(post_list, POSTS_BY_PAGE).get_page(
        request.GET.get('page')
    )
    context = {
        'category': category,
        'page_obj': page_obj,
    }
    return render(request, template, context)


def profile(request, username):
    profile_user = get_object_or_404(
        get_user_model(),
        username=username,
    )
    posts = Post.objects.filter(
        author=profile_user
    ).select_related('author', 'category', 'location')

    if request.user == profile_user:
        posts = posts.annotate(
            comment_count=Count('comment')
        ).order_by('-pub_date',)
    else:
        posts = published_posts(posts)

    page_obj = Paginator(posts, POSTS_BY_PAGE).get_page(
        request.GET.get('page')
    )

    return render(
        request,
        'blog/profile.html',
        {
            'profile': profile_user,
            'page_obj': page_obj,
        },
    )


@login_required
def create_post(request):
    form = PostForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('blog:profile', username=request.user.username)

    context = {'form': form}
    return render(request, 'blog/create.html', context)


class OnlyAuthorMixin(UserPassesTestMixin):

    def test_func(self):
        post = self.get_object()
        return post.author == self.request.user

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            obj = self.get_object()
            post = obj.post if isinstance(obj, Comment) else obj
            return redirect('blog:post_detail', post_id=post.pk)
        return super().handle_no_permission()


class PostListView(ListView):
    model = Post
    template_name = 'blog/index.html'
    paginate_by = POSTS_BY_PAGE

    def get_queryset(self):
        return published_posts(
            Post.objects.select_related('author', 'category', 'location')
        )


class PostUpdateView(LoginRequiredMixin, OnlyAuthorMixin, UpdateView):
    pk_url_kwarg = 'post_id'
    template_name = 'blog/create.html'
    model = Post
    form_class = PostForm

    def get_success_url(self):
        return reverse(
            'blog:post_detail',
            kwargs={'post_id': self.object.pk},
        )


class PostDeleteView(LoginRequiredMixin, OnlyAuthorMixin, DeleteView):
    pk_url_kwarg = 'post_id'
    template_name = 'blog/create.html'
    model = Post

    def get_success_url(self):
        return reverse(
            'blog:profile',
            kwargs={'username': self.object.author.username}
        )


class CommentViewMixin:
    pk_url_kwarg = 'comment_id'
    template_name = 'blog/comment.html'
    model = Comment

    def get_success_url(self):
        return reverse(
            'blog:post_detail',
            kwargs={'post_id': self.object.post_id}
        )


class CommentUpdateView(
    LoginRequiredMixin,
    OnlyAuthorMixin,
    CommentViewMixin,
    UpdateView
):
    form_class = CommentForm


class CommentDeleteView(
    LoginRequiredMixin,
    OnlyAuthorMixin,
    CommentViewMixin,
    DeleteView
):
    pass
