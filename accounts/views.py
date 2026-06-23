from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.db.models import Avg, Max

from placement.models import InterviewResult


def register(request):

    if request.method == "POST":

        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")

        User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        return render(
            request,
            "register.html",
            {
                "message": "Registration Successful!"
            }
        )

    return render(request, "register.html")


def user_login(request):

    if request.method == "POST":

        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            login(request, user)

            return redirect('/accounts/dashboard/')

        else:

            return render(
                request,
                "login.html",
                {
                    "message": "Invalid Username or Password"
                }
            )

    return render(request, "login.html")


def user_logout(request):

    logout(request)

    return redirect('/accounts/dashboard/')


def dashboard(request):

    # Get interview results for logged-in user
    if request.user.is_authenticated:

        results = InterviewResult.objects.filter(
            user=request.user
        ).order_by('created_at')

    else:

        results = InterviewResult.objects.none()

    # Statistics
    total_tests = results.count()

    average_score = results.aggregate(
        Avg('score')
    )['score__avg']

    best_score = results.aggregate(
        Max('score')
    )['score__max']

    # Recent Results
    recent_results = results.order_by(
        '-created_at'
    )[:5]

    # Chart Data
    chart_labels = []
    chart_scores = []

    counter = 1

    for result in results:

        chart_labels.append(f"Test {counter}")
        chart_scores.append(result.score)

        counter += 1

    print("Labels =", chart_labels)
    print("Scores =", chart_scores)

    return render(
        request,
        "dashboard.html",
        {
            "total_tests": total_tests,
            "average_score": round(average_score, 1) if average_score else 0,
            "best_score": best_score if best_score else 0,
            "recent_results": recent_results,
            "chart_labels": chart_labels,
            "chart_scores": chart_scores,
        }
    )