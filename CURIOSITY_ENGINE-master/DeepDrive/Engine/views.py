from django.shortcuts import render, redirect

def home(request):
    # This view is now deprecated, as the story starts from the story_home view.
    return redirect('story_home')
