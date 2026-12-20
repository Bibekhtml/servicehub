import json
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST
from .llm_service import improve_listing_draft, answer_support_question

@login_required
@require_POST
def ai_improve_listing(request):
    try:
        body = json.loads(request.body.decode("utf-8"))
        casual_text = str(body.get("text", "")).strip()
    except (json.JSONDecodeError, UnicodeDecodeError):
        casual_text = request.POST.get("text", "").strip()
    if not casual_text:
        return JsonResponse({"error": "Please type a short description first."}, status=400)
    return JsonResponse(improve_listing_draft(casual_text))

def support_chat_view(request):
    return render(request, "support_bot/chat.html")

@require_POST
def support_ask_api(request):
    try:
        body = json.loads(request.body.decode("utf-8"))
        question = str(body.get("question", "")).strip()
    except (json.JSONDecodeError, UnicodeDecodeError):
        question = request.POST.get("question", "").strip()
    if not question:
        return JsonResponse({"error": "Please enter a question."}, status=400)
    return JsonResponse(answer_support_question(question))
