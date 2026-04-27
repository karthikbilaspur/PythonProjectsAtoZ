"""
NOTE:
This is a COMPACT reference file combining key Django components.
In a real project, split into:
models.py, views.py, urls.py, admin.py, templates/, settings.py
"""

from django.db import models
from django.contrib.auth.models import User
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import path
from django.contrib import admin
from django.contrib.auth.decorators import login_required
from django import forms


# =========================
# MODELS
# =========================

class Post(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published = models.BooleanField(default=True)

    def __str__(self):
        return self.title


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comment by {self.author}"


# =========================
# FORMS
# =========================

class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ["title", "content", "published"]


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["content"]


# =========================
# VIEWS
# =========================

def post_list(request):
    posts = Post.objects.filter(published=True).order_by("-created_at")
    return render(request, "post_list.html", {"posts": posts})


def post_detail(request, pk):
    post = get_object_or_404(Post, pk=pk)

    comments = post.comments.all()
    form = CommentForm()

    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect("login")

        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.author = request.user
            comment.save()
            return redirect("post_detail", pk=pk)

    return render(request, "post_detail.html", {
        "post": post,
        "comments": comments,
        "form": form
    })


@login_required
def post_create(request):
    form = PostForm(request.POST or None)

    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect("post_list")

    return render(request, "post_form.html", {"form": form})


@login_required
def post_edit(request, pk):
    post = get_object_or_404(Post, pk=pk)

    if request.user != post.author:
        return redirect("post_list")

    form = PostForm(request.POST or None, instance=post)

    if form.is_valid():
        form.save()
        return redirect("post_detail", pk=pk)

    return render(request, "post_form.html", {"form": form})


@login_required
def post_delete(request, pk):
    post = get_object_or_404(Post, pk=pk)

    if request.user == post.author:
        post.delete()

    return redirect("post_list")


# =========================
# URLS
# =========================

urlpatterns = [
    path("", post_list, name="post_list"),
    path("post/<int:pk>/", post_detail, name="post_detail"),
    path("post/new/", post_create, name="post_create"),
    path("post/<int:pk>/edit/", post_edit, name="post_edit"),
    path("post/<int:pk>/delete/", post_delete, name="post_delete"),
]


# =========================
# ADMIN
# =========================

@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "created_at", "published")
    search_fields = ("title", "content")


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("post", "author", "created_at")