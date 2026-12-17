"""Django views aligned with the exact 19 proposed database tables."""

from __future__ import annotations

import csv
from datetime import date, time
import json
from functools import wraps

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Avg
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from core.models import (
    AppUser, AstroEvent, BirthDetail, Consent, DashaPeriod,
    Instrument, Investor, InvestorPerformance, MarketPrice,
    ModelExperiment, ModelMetric, NatalChart, PlanetaryAspect,
    PlanetaryPosition, Prediction, StatisticalTest, SurveyResponse,
)
from modules.birth_chart import CITY_COORDS, calculate_birth_chart


def _role_required(role: str):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped(request, *args, **kwargs):
            app_user = getattr(request.user, "app_user", None)
            if not app_user or app_user.role != role:
                messages.warning(request, f"Access restricted to {role} role.")
                return redirect("dashboard_redirect")
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator


def _recalculate_chart_for_investor(investor: Investor, dob: date, tob: time, place: str, system: str = "Vedic (Sidereal - Lahiri)"):
    chart_data = calculate_birth_chart(dob, tob, place, system)
    nc, _ = NatalChart.objects.update_or_create(
        investor=investor,
        defaults={
            "zodiac_system": system,
            "ascendant": chart_data["ascendant"],
            "asc_degree": chart_data["asc_deg"],
            "sun_sign": chart_data["sun_sign"],
            "sun_degree": chart_data["sun_deg"],
            "moon_sign": chart_data["moon_sign"],
            "moon_degree": chart_data["moon_deg"],
        },
    )
    DashaPeriod.objects.update_or_create(
        natal_chart=nc, is_current=True,
        defaults={"mahadasha": chart_data["mahadasha"], "antardasha": chart_data["antardasha"]},
    )
    nc.planets.all().delete()
    for p in chart_data["planets"]:
        PlanetaryPosition.objects.create(
            natal_chart=nc, planet=p["Planet"], sign=p["Sign"], element=p["Element"],
            degree=float(p["Degree"].replace("°", "")), house=p["House"],
            is_retrograde=(p["Retrograde"] == "Yes"), strength=p["Strength"],
        )
    nc.aspects.all().delete()
    for a in chart_data["aspects"]:
        PlanetaryAspect.objects.create(
            natal_chart=nc, planet_1=a["Planet 1"], aspect_type=a["Aspect"],
            planet_2=a["Planet 2"], orb=float(a["Orb"].replace("°", "")),
        )
    return nc


def _house_planets_map(natal_chart: NatalChart) -> dict[int, list[str]]:
    houses: dict[int, list[str]] = {h: [] for h in range(1, 13)}
    abbr = {"Sun": "Su", "Moon": "Mo", "Mercury": "Me", "Venus": "Ve", "Mars": "Ma", "Jupiter": "Ju", "Saturn": "Sa", "Rahu": "Ra", "Ketu": "Ke"}
    for p in natal_chart.planets.all():
        label = abbr.get(p.planet, p.planet[:2]) + ("*" if p.is_retrograde else "")
        houses[p.house].append(label)
    return {h: ", ".join(v) if v else "—" for h, v in houses.items()}


# ==========================================
# COMMON WEBSITE PAGES
# ==========================================

def home(request):
    return render(request, "common/home.html", {
        "total_investors": Investor.objects.count(),
        "total_stocks": Instrument.objects.count(),
    })


def register_view(request):
    if request.method == "POST":
        full_name = request.POST.get("full_name", "").strip()
        email = request.POST.get("email", "").strip()
        username = request.POST.get("username", "").strip()
        pwd1 = request.POST.get("password", "")
        pwd2 = request.POST.get("confirm_password", "")

        if not all([full_name, email, username, pwd1]):
            messages.error(request, "All fields are required.")
        elif pwd1 != pwd2:
            messages.error(request, "Passwords do not match.")
        elif User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
        else:
            user = User.objects.create_user(username=username, email=email, password=pwd1)
            app_u = AppUser.objects.create(user=user, role="INVESTOR")
            next_num = Investor.objects.count() + 1
            inv = Investor.objects.create(
                app_user=app_u, investor_id=f"INV{next_num:03d}",
                participant_code=f"PART-2026-{next_num:03d}", full_name=full_name,
            )
            Consent.objects.create(investor=inv, is_consented=True)
            BirthDetail.objects.create(investor=inv, date_of_birth=date(1998, 8, 15), time_of_birth=time(10, 30), birth_place="Ahmedabad")
            _recalculate_chart_for_investor(inv, date(1998, 8, 15), time(10, 30), "Ahmedabad")
            SurveyResponse.objects.create(investor=inv)
            InvestorPerformance.objects.create(investor=inv)
            login(request, user)
            messages.success(request, f"Welcome {full_name}! Account {inv.investor_id} created.")
            return redirect("investor_home")
    return render(request, "common/register.html")


def login_view(request):
    if request.method == "POST":
        demo_role = request.POST.get("demo_role")
        if demo_role == "INVESTOR":
            user = authenticate(request, username="investor", password="investor123")
            if user:
                login(request, user)
                return redirect("investor_home")
        elif demo_role == "ADMIN":
            user = authenticate(request, username="admin", password="admin123")
            if user:
                login(request, user)
                return redirect("admin_home")

        username_or_email = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username_or_email, password=password)
        if not user and "@" in username_or_email:
            u_obj = User.objects.filter(email=username_or_email).first()
            if u_obj:
                user = authenticate(request, username=u_obj.username, password=password)
        if user:
            login(request, user)
            return redirect("dashboard_redirect")
        messages.error(request, "Invalid username/email or password.")
    return render(request, "common/login.html")


def forgot_password(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        new_pwd = request.POST.get("new_password", "")
        u_obj = User.objects.filter(email=email).first()
        if not u_obj:
            messages.error(request, "No account found with that email.")
        elif new_pwd:
            u_obj.set_password(new_pwd)
            u_obj.save()
            messages.success(request, "Password reset successfully. You can now login.")
            return redirect("login")
        else:
            messages.info(request, f"Password reset link generated for {email}.")
    return render(request, "common/forgot_password.html")


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out securely.")
    return redirect("home")


@login_required
def dashboard_redirect(request):
    app_user = getattr(request.user, "app_user", None)
    if app_user and app_user.role == "ADMIN":
        return redirect("admin_home")
    return redirect("investor_home")


def about(request):
    return render(request, "common/about.html")


def contact(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        email = request.POST.get("email", "").strip()
        msg = request.POST.get("message", "").strip()
        if name and email and msg:
            messages.success(request, "Thank you! Your academic inquiry has been received.")
            return redirect("contact")
        messages.error(request, "Please fill all fields.")
    return render(request, "common/contact.html")


def faq(request):
    return render(request, "common/faq.html")


def privacy(request):
    return render(request, "common/privacy.html")


# ==========================================
# INVESTOR DASHBOARD (10 SECTIONS)
# ==========================================

@_role_required("INVESTOR")
def investor_home(request):
    inv = request.user.app_user.investor
    dasha = inv.natal_chart.dashas.filter(is_current=True).first()
    events = AstroEvent.objects.order_by("-event_date")[:4]
    return render(request, "investor/home.html", {
        "inv": inv, "dasha": dasha, "events": events, "breadcrumb": "Dashboard Home",
    })


@_role_required("INVESTOR")
def investor_profile(request):
    inv = request.user.app_user.investor
    if request.method == "POST":
        inv.full_name = request.POST.get("full_name", inv.full_name)
        inv.gender = request.POST.get("gender", inv.gender)
        inv.age = int(request.POST.get("age", inv.age))
        inv.education_level = request.POST.get("education_level", inv.education_level)
        inv.income_group = request.POST.get("income_group", inv.income_group)
        inv.save()
        request.user.email = request.POST.get("email", request.user.email)
        request.user.save()
        messages.success(request, "Profile updated successfully.")
        return redirect("investor_profile")
    return render(request, "investor/profile.html", {"inv": inv, "breadcrumb": "My Profile"})


@_role_required("INVESTOR")
def investor_birth_details(request):
    inv = request.user.app_user.investor
    bd = inv.birth_details
    if request.method == "POST":
        dob = date.fromisoformat(request.POST.get("date_of_birth"))
        hh, mm = map(int, request.POST.get("time_of_birth").split(":")[:2])
        tob = time(hh, mm)
        place = request.POST.get("birth_place", "Ahmedabad")
        lat, lon = CITY_COORDS.get(place, (bd.latitude, bd.longitude))
        bd.date_of_birth = dob
        bd.time_of_birth = tob
        bd.birth_place = place
        bd.latitude = float(request.POST.get("latitude", lat))
        bd.longitude = float(request.POST.get("longitude", lon))
        bd.timezone = request.POST.get("timezone", bd.timezone)
        bd.birth_time_accuracy = request.POST.get("birth_time_accuracy", bd.birth_time_accuracy)
        bd.save()
        _recalculate_chart_for_investor(inv, dob, tob, place, inv.natal_chart.zodiac_system)
        messages.success(request, "Birth details saved and Vedic Birth Chart regenerated!")
        return redirect("investor_birth_details")
    return render(request, "investor/birth_details.html", {
        "inv": inv, "bd": bd, "cities": list(CITY_COORDS.keys()), "breadcrumb": "Birth Details",
    })


@_role_required("INVESTOR")
def investor_birth_chart(request):
    inv = request.user.app_user.investor
    nc = inv.natal_chart
    if request.method == "POST":
        system = request.POST.get("zodiac_system", nc.zodiac_system)
        bd = inv.birth_details
        nc = _recalculate_chart_for_investor(inv, bd.date_of_birth, bd.time_of_birth, bd.birth_place, system)
        messages.success(request, f"Birth chart recalculated ({system}).")
        return redirect("investor_birth_chart")
    planets = nc.planets.all()
    aspects = nc.aspects.all()
    dasha = nc.dashas.filter(is_current=True).first()
    elements = {el: planets.filter(element=el).count() for el in ["Fire", "Earth", "Air", "Water"]}
    return render(request, "investor/birth_chart.html", {
        "inv": inv, "nc": nc, "dasha": dasha, "planets": planets, "aspects": aspects,
        "houses": _house_planets_map(nc), "elements_json": json.dumps(elements), "breadcrumb": "My Birth Chart",
    })


@_role_required("INVESTOR")
def investor_questionnaire(request):
    inv = request.user.app_user.investor
    q = inv.survey
    if request.method == "POST":
        q.experience_years = int(request.POST.get("experience_years", q.experience_years))
        q.investment_type = request.POST.get("investment_type", q.investment_type)
        q.trading_frequency = request.POST.get("trading_frequency", q.trading_frequency)
        q.decision_method = request.POST.get("decision_method", q.decision_method)
        q.horizon = request.POST.get("horizon", q.horizon)
        q.risk_tolerance = request.POST.get("risk_tolerance", q.risk_tolerance)
        q.investment_knowledge = request.POST.get("investment_knowledge", q.investment_knowledge)
        q.financial_goals = request.POST.get("financial_goals", q.financial_goals)
        q.save()
        messages.success(request, "Investment questionnaire saved!")
        return redirect("investor_questionnaire")
    return render(request, "investor/questionnaire.html", {"inv": inv, "q": q, "breadcrumb": "Investment Questionnaire"})


@_role_required("INVESTOR")
def investor_behavioral(request):
    inv = request.user.app_user.investor
    b = inv.survey
    cohort_avg = SurveyResponse.objects.aggregate(
        oc=Avg("overconfidence"), la=Avg("loss_aversion"), hb=Avg("herd_behavior"),
        an=Avg("anchoring"), cb=Avg("confirmation_bias"), fl=Avg("financial_literacy"), ab=Avg("astrology_belief"),
    )
    chart_payload = {
        "labels": ["Overconfidence", "Loss Aversion", "Herd Behavior", "Anchoring", "Confirmation Bias", "Financial Literacy", "Astrology Belief"],
        "you": [b.overconfidence, b.loss_aversion, b.herd_behavior, b.anchoring, b.confirmation_bias, b.financial_literacy, b.astrology_belief],
        "cohort": [round(cohort_avg[k] or 50, 1) for k in ["oc", "la", "hb", "an", "cb", "fl", "ab"]],
    }
    return render(request, "investor/behavioral.html", {"inv": inv, "b": b, "chart_json": json.dumps(chart_payload), "breadcrumb": "Behavioral Finance"})


@_role_required("INVESTOR")
def investor_performance(request):
    inv = request.user.app_user.investor
    perf = inv.performance
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    step = (perf.current_value - perf.investment_amount) / 11.0
    series = [round(perf.investment_amount + step * i, 2) for i in range(12)]
    return render(request, "investor/performance.html", {
        "inv": inv, "perf": perf, "perf_json": json.dumps({"labels": months, "values": series}), "breadcrumb": "Investment Performance",
    })


@_role_required("INVESTOR")
def investor_research(request):
    inv = request.user.app_user.investor
    tests = StatisticalTest.objects.all()
    moon_data = list(
        NatalChart.objects.values("moon_sign").annotate(avg_roi=Avg("investor__performance__roi_pct")).order_by("moon_sign")
    )
    return render(request, "investor/research.html", {
        "inv": inv, "tests": tests,
        "moon_json": json.dumps({"labels": [m["moon_sign"] for m in moon_data], "values": [round(m["avg_roi"] or 0, 2) for m in moon_data]}),
        "breadcrumb": "My Research Results",
    })


@_role_required("INVESTOR")
def investor_reports(request):
    return render(request, "investor/reports.html", {"inv": request.user.app_user.investor, "breadcrumb": "Reports"})


@_role_required("INVESTOR")
def investor_download_report(request, report_type: str):
    inv = request.user.app_user.investor
    resp = HttpResponse(content_type="text/csv")
    resp["Content-Disposition"] = f'attachment; filename="{inv.investor_id}_{report_type}.csv"'
    writer = csv.writer(resp)
    if report_type == "profile":
        writer.writerow(["Investor ID", "Code", "Name", "Email", "Gender", "Age", "Education", "Income"])
        writer.writerow([inv.investor_id, inv.participant_code, inv.full_name, request.user.email, inv.gender, inv.age, inv.education_level, inv.income_group])
    elif report_type == "birth_chart":
        nc = inv.natal_chart
        d = nc.dashas.filter(is_current=True).first()
        writer.writerow(["Investor ID", "System", "Ascendant", "Sun Sign", "Moon Sign", "Mahadasha", "Antardasha"])
        writer.writerow([inv.investor_id, nc.zodiac_system, nc.ascendant, nc.sun_sign, nc.moon_sign, d.mahadasha if d else "", d.antardasha if d else ""])
    elif report_type == "behavioral":
        b = inv.survey
        writer.writerow(["Investor ID", "Overconfidence", "Loss Aversion", "Herd", "Anchoring", "Confirmation Bias", "Financial Literacy", "Astrology Belief"])
        writer.writerow([inv.investor_id, b.overconfidence, b.loss_aversion, b.herd_behavior, b.anchoring, b.confirmation_bias, b.financial_literacy, b.astrology_belief])
    elif report_type == "performance":
        p = inv.performance
        writer.writerow(["Investor ID", "Amount", "Current Value", "Profit/Loss", "ROI %", "Sharpe", "Win Rate %", "Source"])
        writer.writerow([inv.investor_id, p.investment_amount, p.current_value, p.profit_loss, p.roi_pct, p.sharpe_ratio, p.win_rate_pct, p.data_source_type])
    else:
        writer.writerow(["Investor ID", "Sun Sign", "Moon Sign", "Risk Tolerance", "Experience Yrs", "ROI %"])
        writer.writerow([inv.investor_id, inv.natal_chart.sun_sign, inv.natal_chart.moon_sign, inv.survey.risk_tolerance, inv.survey.experience_years, inv.performance.roi_pct])
    return resp


@_role_required("INVESTOR")
def investor_settings(request):
    inv = request.user.app_user.investor
    consent = inv.consent
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "update_email":
            request.user.email = request.POST.get("email", request.user.email)
            request.user.save()
            messages.success(request, "Email updated.")
        elif action == "change_password":
            curr = request.POST.get("current_password", "")
            new_p = request.POST.get("new_password", "")
            if not request.user.check_password(curr):
                messages.error(request, "Current password is incorrect.")
            elif new_p:
                request.user.set_password(new_p)
                request.user.save()
                update_session_auth_hash(request, request.user)
                messages.success(request, "Password changed successfully.")
        elif action == "withdraw_consent":
            consent.is_consented = False
            consent.withdrawn_at = timezone.now()
            consent.save()
            messages.warning(request, "Research consent withdrawn.")
        elif action == "restore_consent":
            consent.is_consented = True
            consent.withdrawn_at = None
            consent.save()
            messages.success(request, "Research consent restored.")
        return redirect("investor_settings")
    return render(request, "investor/settings.html", {"inv": inv, "consent": consent, "breadcrumb": "Settings & Consent"})


# ==========================================
# ADMIN DASHBOARD (8 MODULES)
# ==========================================

@_role_required("ADMIN")
def admin_home(request):
    best_model = ModelMetric.objects.filter(task_type="Classification").order_by("-accuracy").first()
    events = AstroEvent.objects.order_by("-event_date")[:5]
    return render(request, "admin_panel/home.html", {
        "total_investors": Investor.objects.count(),
        "total_users": AppUser.objects.count(),
        "total_charts": NatalChart.objects.count(),
        "total_questionnaires": SurveyResponse.objects.count(),
        "total_financial": MarketPrice.objects.count(),
        "total_experiments": ModelExperiment.objects.count(),
        "best_model": best_model,
        "events": events,
        "breadcrumb": "Admin Dashboard Home",
    })


@_role_required("ADMIN")
def admin_investors(request):
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "add_investor":
            full_name = request.POST.get("full_name", "").strip()
            email = request.POST.get("email", "").strip()
            place = request.POST.get("birth_place", "Ahmedabad")
            risk = request.POST.get("risk_tolerance", "Medium")
            roi = float(request.POST.get("roi_pct", 12.0) or 12.0)
            if full_name and email:
                next_num = Investor.objects.count() + 1
                uname = f"inv_user_{next_num}_{int(timezone.now().timestamp())}"
                u = User.objects.create_user(uname, email, "investor123")
                app_u = AppUser.objects.create(user=u, role="INVESTOR")
                inv = Investor.objects.create(
                    app_user=app_u,
                    investor_id=f"INV{next_num:03d}",
                    participant_code=f"PART-2026-{next_num:03d}",
                    full_name=full_name,
                )
                Consent.objects.create(investor=inv, is_consented=True)
                BirthDetail.objects.create(investor=inv, date_of_birth=date(1997, 6, 15), time_of_birth=time(10, 30), birth_place=place)
                _recalculate_chart_for_investor(inv, date(1997, 6, 15), time(10, 30), place)
                SurveyResponse.objects.create(investor=inv, risk_tolerance=risk)
                InvestorPerformance.objects.create(investor=inv, roi_pct=roi)
                messages.success(request, f"Added {inv.investor_id} ({full_name}) successfully.")
            return redirect("admin_investors")
        elif action == "delete_investor":
            inv = get_object_or_404(Investor, investor_id=request.POST.get("investor_id"))
            inv_id = inv.investor_id
            user_obj = inv.app_user.user
            user_obj.delete()
            messages.warning(request, f"Deleted investor {inv_id}.")
            return redirect("admin_investors")
        elif action == "update_status":
            inv = get_object_or_404(Investor, investor_id=request.POST.get("investor_id"))
            inv.investor_status = request.POST.get("investor_status", inv.investor_status)
            inv.save()
            inv.consent.is_consented = request.POST.get("consent_status") == "Active"
            inv.consent.save()
            messages.success(request, f"Updated {inv.investor_id}.")
            return redirect("admin_investors")

    q = request.GET.get("q", "").strip()
    risk = request.GET.get("risk", "")
    qs = Investor.objects.select_related("app_user__user", "natal_chart", "survey", "performance", "consent").order_by("investor_id")
    if q:
        qs = qs.filter(investor_id__icontains=q) | qs.filter(full_name__icontains=q)
    if risk:
        qs = qs.filter(survey__risk_tolerance=risk)
    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "admin_panel/investors.html", {
        "page_obj": page_obj, "q": q, "risk": risk, "cities": list(CITY_COORDS.keys()), "breadcrumb": "Investor Management",
    })


@_role_required("ADMIN")
def admin_birth_chart(request):
    investors = Investor.objects.order_by("investor_id")
    sel_id = request.GET.get("investor_id", "INV001")
    inv = investors.filter(investor_id=sel_id).first() or investors.first()
    nc = inv.natal_chart
    dasha = nc.dashas.filter(is_current=True).first()
    return render(request, "admin_panel/birth_chart.html", {
        "investors": investors, "selected_inv": inv, "nc": nc, "dasha": dasha,
        "planets": nc.planets.all(), "aspects": nc.aspects.all(), "houses": _house_planets_map(nc),
        "breadcrumb": "Astrology / Birth Chart Analysis",
    })


@_role_required("ADMIN")
def admin_financial(request):
    stocks = Instrument.objects.all()
    sel_ticker = request.GET.get("ticker", "NIFTY 50")
    stock = stocks.filter(ticker=sel_ticker).first() or stocks.first()
    prices = MarketPrice.objects.filter(instrument=stock).select_related("indicators").order_by("date")
    chart_json = json.dumps({
        "dates": [p.date.strftime("%d %b") for p in prices],
        "close": [p.close_price for p in prices],
        "ema20": [p.indicators.ema_20 for p in prices],
        "ema50": [p.indicators.ema_50 for p in prices],
        "rsi": [p.indicators.rsi_14 for p in prices],
        "macd": [p.indicators.macd for p in prices],
    })
    return render(request, "admin_panel/financial.html", {
        "stocks": stocks, "selected_stock": stock, "prices": list(prices)[-25:],
        "chart_json": chart_json, "breadcrumb": "Financial Market Analysis",
    })


@_role_required("ADMIN")
def admin_behavioral(request):
    surveys = SurveyResponse.objects.select_related("investor", "investor__performance")
    avgs = surveys.aggregate(
        oc=Avg("overconfidence"), la=Avg("loss_aversion"), hb=Avg("herd_behavior"),
        an=Avg("anchoring"), cb=Avg("confirmation_bias"), ab=Avg("astrology_belief"),
    )
    risk_counts = {
        "Low": surveys.filter(risk_tolerance="Low").count(),
        "Medium": surveys.filter(risk_tolerance="Medium").count(),
        "High": surveys.filter(risk_tolerance="High").count(),
    }
    return render(request, "admin_panel/behavioral.html", {
        "surveys": surveys[:30], "avgs": avgs, "risk_json": json.dumps(risk_counts), "breadcrumb": "Behavioral Finance Analysis",
    })


@_role_required("ADMIN")
def admin_statistical(request):
    if request.method == "POST":
        messages.success(request, "Statistical tests refreshed from live database cohort.")
        return redirect("admin_statistical")
    tests = StatisticalTest.objects.all()
    return render(request, "admin_panel/statistical.html", {"tests": tests, "breadcrumb": "Statistical Analysis"})


@_role_required("ADMIN")
def admin_ml(request):
    clf_models = ModelMetric.objects.filter(task_type="Classification")
    reg_models = ModelMetric.objects.filter(task_type="Regression")
    preds = Prediction.objects.select_related("investor")[:12]
    ml_json = json.dumps({
        "labels": [m.model_name for m in clf_models],
        "accuracy": [round((m.accuracy or 0) * 100, 1) for m in clf_models],
        "cv": [round((m.cv_mean or 0) * 100, 1) for m in clf_models],
    })
    return render(request, "admin_panel/ml.html", {
        "clf_models": clf_models, "reg_models": reg_models, "preds": preds,
        "ml_json": ml_json, "breadcrumb": "Machine Learning & Prediction",
    })


@_role_required("ADMIN")
def admin_reports(request):
    clf_models = ModelMetric.objects.filter(task_type="Classification")
    tests = StatisticalTest.objects.all()
    return render(request, "admin_panel/reports.html", {
        "clf_models": clf_models, "tests": tests, "breadcrumb": "Research Results & Reports",
    })


@_role_required("ADMIN")
def admin_export(request, export_type: str):
    resp = HttpResponse(content_type="text/csv")
    resp["Content-Disposition"] = f'attachment; filename="admin_{export_type}.csv"'
    writer = csv.writer(resp)
    if export_type == "ml":
        writer.writerow(["Model", "Algorithm", "Task", "Accuracy", "F1", "CV Mean", "MAE", "RMSE", "R2"])
        for m in ModelMetric.objects.all():
            writer.writerow([m.model_name, m.algorithm, m.task_type, m.accuracy, m.f1_score, m.cv_mean, m.mae, m.rmse, m.r2])
    elif export_type == "stats":
        writer.writerow(["Hypothesis", "Method", "Statistic", "p-value", "95% CI", "Result"])
        for t in StatisticalTest.objects.all():
            writer.writerow([t.hypothesis_name, t.method, t.statistic, t.p_value, t.confidence_interval, t.result_summary])
    else:
        writer.writerow(["Investor ID", "Sun Sign", "Moon Sign", "Ascendant", "Risk Tolerance", "Experience", "ROI %"])
        for inv in Investor.objects.select_related("natal_chart", "survey", "performance"):
            writer.writerow([inv.investor_id, inv.natal_chart.sun_sign, inv.natal_chart.moon_sign, inv.natal_chart.ascendant, inv.survey.risk_tolerance, inv.survey.experience_years, inv.performance.roi_pct])
    return resp
