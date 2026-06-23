from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Max

import google.generativeai as genai
from dotenv import load_dotenv
import os
import re

from placement.models import InterviewResult

# Load Environment Variables
load_dotenv()

# Configure Gemini
genai.configure(
    api_key=os.getenv("GEMINI_API_KEY")
)

model = genai.GenerativeModel("gemini-2.5-flash")


# ==========================
# HOME PAGE
# ==========================
def home(request):

    # if request.user.is_authenticated:
    #     return redirect('/accounts/dashboard/')

    questions = ""
    feedback = ""

    if request.method == "POST":

        action = request.POST.get("action")
        topic = request.POST.get("topic")

        # Generate Questions
        if action == "generate":

            try:

                prompt = f"""
Generate exactly 5 {topic} interview questions for a fresher.

Rules:
- Only return questions.
- Do not provide answers.
- Do not provide explanations.
- Number the questions from 1 to 5.
"""

                response = model.generate_content(prompt)
                questions = response.text

            except Exception as e:

                 print("Gemini Error:", e)

                 questions = (
                    "Unable to generate questions right now."
                    )

        # Evaluate Answer
        elif action == "evaluate":

            answer = request.POST.get("answer")

            try:

                prompt = f"""
Evaluate this interview answer.

Answer:
{answer}

Give output in this format:

Score: X/10

Strengths:
- point 1
- point 2

Weak Areas:
- point 1
- point 2

Suggestions:
- point 1
- point 2
"""

                response = model.generate_content(prompt)

                feedback = response.text

                match = re.search(
                    r"Score:\s*(\d+)",
                    feedback
                )

                score = int(
                    match.group(1)
                ) if match else 0

                if request.user.is_authenticated:

                    InterviewResult.objects.create(
                        user=request.user,
                        topic=topic,
                        score=score,
                        feedback=feedback
                    )

            except Exception:

                feedback = (
                    "Unable to evaluate answer right now."
                )

    return render(
        request,
        "home.html",
        {
            "questions": questions,
            "feedback": feedback
        }
    )


# ==========================
# PROGRESS REPORT
# ==========================
@login_required(login_url='/accounts/login/')
def progress_report(request):

    results = InterviewResult.objects.filter(
        user=request.user
    ).order_by("-created_at")

    return render(
        request,
        "progress_report.html",
        {
            "results": results
        }
    )


# ==========================
# ASK AI DOUBT
# ==========================
@login_required(login_url='/accounts/login/')
def ask_doubt(request):

    answer = ""

    if request.method == "POST":

        doubt = request.POST.get("doubt")

        prompt = f"""
You are an interview preparation assistant.

Answer the question in a professional and concise way.

Rules:
- Maximum 100 words
- No greetings
- No introductions
- No unnecessary explanations
- Use bullet points
- Give interview-focused answers

Question:

{doubt}
"""

        try:

            response = model.generate_content(prompt)

            answer = response.text

        except Exception:

            answer = (
                "Unable to generate answer right now."
            )

    return render(
        request,
        "ask_doubt.html",
        {
            "answer": answer
        }
    )


# ==========================
# MOCK INTERVIEW
# ==========================
@login_required(login_url='/accounts/login/')
def mock_interview(request):

    question = ""

    if request.method == "POST":

        topic = request.POST.get("topic")

        prompt = f"""
Generate ONE interview question for a fresher on {topic}.

Rules:
- Only return the question.
- No answer.
- No explanation.
"""

        try:

            response = model.generate_content(prompt)

            question = response.text

        except Exception as e:

            question = (
                "Gemini API quota exceeded. "
                "Please wait and try again."
            )

            print("Gemini Error:", e)

    return render(
        request,
        "mock_interview.html",
        {
            "question": question
        }
    )


# ==========================
# INTERVIEW HISTORY
# ==========================
@login_required(login_url='/accounts/login/')
def interview_history(request):

    results = InterviewResult.objects.filter(
        user=request.user
    ).order_by("-created_at")

    total_tests = results.count()

    average_score = (
        results.aggregate(
            Avg("score")
        )["score__avg"]
        or 0
    )

    best_score = (
        results.aggregate(
            Max("score")
        )["score__max"]
        or 0
    )

    return render(
        request,
        "interview_history.html",
        {
            "results": results,
            "total_tests": total_tests,
            "average_score": round(
                average_score,
                1
            ),
            "best_score": best_score
        }
    )


# ==========================
# VIEW FEEDBACK
# ==========================
@login_required(login_url='/accounts/login/')
def view_feedback(request, result_id):

    result = InterviewResult.objects.get(
        id=result_id,
        user=request.user
    )

    return render(
        request,
        "view_feedback.html",
        {
            "result": result
        }
    )