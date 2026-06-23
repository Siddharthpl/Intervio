from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Max

from dotenv import load_dotenv
from groq import Groq

import os
import re

from placement.models import InterviewResult

# Load Environment Variables
load_dotenv()

# Configure Groq
client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)


def ask_groq(prompt):
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    return response.choices[0].message.content


# ==========================
# HOME PAGE
# ==========================
def home(request):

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

                questions = ask_groq(prompt)

            except Exception as e:

                print("GENERATION ERROR =", e)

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

                feedback = ask_groq(prompt)

                match = re.search(
                    r"Score:\s*(\d+)",
                    feedback
                )

                score = int(
                    match.group(1)
                ) if match else 0

                if request.user.is_authenticated:

                    print("TOPIC =", topic)
                    print("SCORE =", score)

                    InterviewResult.objects.create(
                        user=request.user,
                        topic=topic,
                        score=score,
                        feedback=feedback
                    )

            except Exception as e:

                print("EVALUATION ERROR =", e)

                feedback = (
                    "Unable to evaluate answer right now."
                )

    return render(
        request,
        "home.html",
        {
            "questions": questions,
            "feedback": feedback,
            "topic": topic if request.method == "POST" else "",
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

            answer = ask_groq(prompt)

        except Exception as e:

            print("DOUBT ERROR =", e)

            answer = (
                "Unable to answer right now."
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
    feedback = ""

    if request.method == "POST":

        action = request.POST.get("action")

        # ==========================
        # START INTERVIEW
        # ==========================
        if action == "start":

            role = request.POST.get("role")
            difficulty = request.POST.get("difficulty")
            skills = request.POST.getlist("skills")

            try:

                skills_text = ", ".join(skills)

                prompt = f"""
You are an expert technical interviewer.

Role:
{role}

Skills:
{skills_text}

Difficulty:
{difficulty}

Generate EXACTLY 10 UNIQUE interview questions.

Rules:
1. Questions must come ONLY from selected skills.
2. No repeated questions.
3. Difficulty must match {difficulty}.
4. Number questions from 1 to 10.
5. Return only questions.
"""

                response = ask_groq(prompt)

                questions = []

                for line in response.split("\n"):

                    line = line.strip()

                    if line:
                        questions.append(line)

                request.session["questions"] = questions
                request.session["question_number"] = 1
                request.session["total_score"] = 0
                request.session["all_feedback"] = []
                request.session["role"] = role
                request.session["difficulty"] = difficulty
                request.session["skills"] = skills

                if questions:
                    question = questions[0]

            except Exception as e:

                print("MOCK INTERVIEW ERROR =", e)

                question = "Unable to generate questions."

        # ==========================
        # SUBMIT ANSWER
        # ==========================
        elif action == "submit_answer":

            answer = request.POST.get("answer")

            questions = request.session.get(
                "questions",
                []
            )

            question_number = request.session.get(
                "question_number",
                1
            )

            if not questions:

                feedback = "No interview questions found."

            else:

                current_question = questions[
                    question_number - 1
                ]

                try:

                    evaluation_prompt = f"""
You are an interview evaluator.

Question:
{current_question}

Candidate Answer:
{answer}

Evaluate the answer.

Return ONLY in this format:

Score: X/10

Feedback:
2-3 lines feedback.
"""

                    evaluation = ask_groq(
                        evaluation_prompt
                    )

                    match = re.search(
                        r"Score:\s*(\d+)",
                        evaluation
                    )

                    score = min(
                        int(match.group(1)),
                        10
                    ) if match else 0

                    total_score = request.session.get(
                        "total_score",
                        0
                    )

                    total_score += score

                    request.session[
                        "total_score"
                    ] = total_score

                    all_feedback = request.session.get(
                        "all_feedback",
                        []
                    )

                    all_feedback.append(
                        evaluation
                    )

                    request.session[
                        "all_feedback"
                    ] = all_feedback

                except Exception as e:

                    print(
                        "EVALUATION ERROR =",
                        e
                    )

                # NEXT QUESTION
                if question_number < len(questions):

                    question = questions[
                        question_number
                    ]

                    request.session[
                        "question_number"
                    ] = question_number + 1

                else:

                    final_score = request.session.get(
                        "total_score",
                        0
                    )
                    final_score_out_of_10 = round(
                         final_score/10,
                         1
                    )
                    
                    average_score = (
                        InterviewResult.objects.filter(
                            user=request.user
                        ).aggregate(
                            Avg("score")
                        )["score__avg"]
                        or 0
                    )

                    show_popup = (
                        final_score_out_of_10 > average_score
                    )
                    if show_popup:
                        popup_message = (
                                    "Great job! You scored higher than your average. 🎉"
                                )
                    else:
                        popup_message = (
                        "Keep practicing! Every interview makes you stronger. 💪"
                    )
                        
                    all_feedback = request.session.get(
                        "all_feedback",
                        []
                    )

                    feedback = f"""
🎉 Interview Completed!

🏆 Final Score: {final_score}/100

📋 Detailed Feedback

==================================================

{chr(10).join(all_feedback)}
"""

                    InterviewResult.objects.create(
                        user=request.user,
                        topic="Mock Interview",
                        score=round(final_score/10),
                        feedback=feedback
                    )

                    # Clear interview session data
                    request.session.pop(
                        "questions",
                        None
                    )

                    request.session.pop(
                        "question_number",
                        None
                    )

                    request.session.pop(
                        "total_score",
                        None
                    )

                    request.session.pop(
                        "all_feedback",
                        None
                    )
                    request.session.pop(
                        "role",
                        None
                    )
                    request.session.pop(
                        "difficulty",
                        None
                    )
                    request.session.pop(
                        "skills",
                        None

                    )

        # ==========================
        # PAGE REFRESH HANDLING
        # ==========================
        else:

            questions = request.session.get(
                "questions",
                []
            )

            question_number = request.session.get(
                "question_number",
                1
            )

            if (
                questions
                and question_number <= len(questions)
            ):

                question = questions[
                    question_number - 1
                ]

    return render(
    request,
    "mock_interview.html",
    {
        "question": question,
        "feedback": feedback,
        "question_number": request.session.get(
            "question_number",
            1
        ),
        "show_popup": locals().get(
            "show_popup",
            False
        ),
        "final_score": locals().get(
            "final_score",
            0
        ),
        "average_score": locals().get(
            "average_score",
            0
        ),
        "popup_message": locals().get(
             "popup_message",
              ""
        ),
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