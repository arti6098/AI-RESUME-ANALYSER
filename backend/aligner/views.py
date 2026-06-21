@csrf_exempt
def analyze_resume(request):

    # 🚨 Only allow POST (clean handling instead of @require_http_methods)
    if request.method != "POST":
        return JsonResponse({"error": "POST request required"}, status=405)

    role = request.POST.get("role", "").strip()
    if not role:
        return JsonResponse({"error": "role is required"}, status=400)

    resume_file = request.FILES.get("resume")
    resume_text = extract_resume_text(resume_file)

    # ── Build input for AI ──
    if resume_text and resume_text.strip():
        user_part = f"""
Target role: {role}

Resume:
{resume_text[:8000]}
"""
    else:
        user_part = f"""
Target role: {role}

No resume provided. Perform a general industry gap analysis assuming a mid-level candidate.
"""

    prompt = f"{ANALYZE_PROMPT}\n\n{user_part}"

    # ── Call Gemini ──
    try:
        raw = call_gemini(prompt)
    except Exception as e:
        return JsonResponse(
            {"error": f"Gemini API error: {str(e)}"},
            status=500
        )

    # ── Parse JSON safely ──
    try:
        data = parse_json_safe(raw)
    except Exception:
        return JsonResponse(
            {"error": "Invalid JSON from AI", "raw": raw},
            status=500
        )

    # ── Safety fallbacks (prevents frontend crash) ──
    data.setdefault("score", 0)
    data.setdefault("summary", "")
    data.setdefault("skill_scores", {})
    data.setdefault("strengths", [])
    data.setdefault("gaps", [])
    data.setdefault("certs", [])
    data.setdefault("projects", [])

    return JsonResponse(data)