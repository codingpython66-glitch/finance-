"""Management command to seed all 19 proposed database tables with demo research data."""

from datetime import date, time, timedelta
import numpy as np
import pandas as pd
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from core.models import (
    AppUser, AstroEvent, BirthDetail, Consent, DashaPeriod, DataSource,
    Instrument, Investor, InvestorPerformance, MarketPrice, ModelExperiment,
    ModelMetric, NatalChart, PlanetaryAspect, PlanetaryPosition, Prediction,
    StatisticalTest, SurveyResponse, TechnicalIndicator,
)
from modules.birth_chart import CITY_COORDS, calculate_birth_chart


class Command(BaseCommand):
    help = "Seed all 19 proposed tables for Interlinking Astrology & Finance."

    def handle(self, *args, **options):
        if AppUser.objects.exists():
            self.stdout.write(self.style.WARNING("Database already seeded."))
            return

        rng = np.random.default_rng(42)

        admin_user = User.objects.create_superuser("admin", "admin@astrofinance.edu", "admin123")
        AppUser.objects.create(user=admin_user, role="ADMIN")

        exp_obj = ModelExperiment.objects.create(
            name="Astrology vs Conventional Investor Risk & ROI Study",
            dataset_scope="Full Integrated Cohort (Demo)",
            feature_groups="Conventional + Behavioral + Financial + Astrology",
            split_strategy="80/20 + 5-Fold CV",
        )

        cities = list(CITY_COORDS.keys())
        risks = ["Low", "Medium", "High"]
        freqs = ["Monthly", "Weekly", "Daily", "Long-Term"]
        genders = ["Male", "Female", "Other"]
        edus = ["Bachelor's", "Master's", "PhD", "Professional"]
        incomes = ["< ₹5L", "₹5L – ₹12L", "₹12L – ₹25L", "> ₹25L"]
        inv_types = ["Equity", "Mutual Funds", "Derivatives", "Mixed"]
        decisions = ["Fundamental", "Technical", "Advisor / News", "Intuition / Astro"]
        accs = ["Exact (Hospital Record)", "Approximate (±15 min)", "Estimated"]

        for i in range(1, 61):
            uname = "investor" if i == 1 else f"investor{i:03d}"
            pwd = "investor123" if i == 1 else f"pass{i:03d}!"
            u = User.objects.create_user(uname, f"{uname}@research.edu", pwd)
            app_u = AppUser.objects.create(user=u, role="INVESTOR")

            dob = date(1975, 1, 1) + timedelta(days=int(rng.integers(0, 10500)))
            tob = time(int(rng.integers(0, 24)), int(rng.choice([0, 15, 30, 45])))
            place = str(rng.choice(cities))
            chart = calculate_birth_chart(dob, tob, place)

            inv = Investor.objects.create(
                app_user=app_u,
                investor_id=f"INV{i:03d}",
                participant_code=f"PART-2026-{i:03d}",
                full_name=f"Participant {i:03d}",
                gender=str(rng.choice(genders, p=[0.62, 0.36, 0.02])),
                age=2026 - dob.year,
                education_level=str(rng.choice(edus)),
                income_group=str(rng.choice(incomes)),
                investor_status="Verified" if i <= 54 else "Pending Review",
            )
            Consent.objects.create(investor=inv, is_consented=True)
            BirthDetail.objects.create(
                investor=inv, date_of_birth=dob, time_of_birth=tob, birth_place=place,
                latitude=chart["latitude"], longitude=chart["longitude"],
                timezone=chart["timezone"], birth_time_accuracy=str(rng.choice(accs, p=[0.55, 0.35, 0.10])),
            )
            nc = NatalChart.objects.create(
                investor=inv, zodiac_system="Vedic (Sidereal - Lahiri)",
                ascendant=chart["ascendant"], asc_degree=chart["asc_deg"],
                sun_sign=chart["sun_sign"], sun_degree=chart["sun_deg"],
                moon_sign=chart["moon_sign"], moon_degree=chart["moon_deg"],
            )
            DashaPeriod.objects.create(natal_chart=nc, mahadasha=chart["mahadasha"], antardasha=chart["antardasha"], is_current=True)
            for p in chart["planets"]:
                PlanetaryPosition.objects.create(
                    natal_chart=nc, planet=p["Planet"], sign=p["Sign"], element=p["Element"],
                    degree=float(p["Degree"].replace("°", "")), house=p["House"],
                    is_retrograde=(p["Retrograde"] == "Yes"), strength=p["Strength"],
                )
            for a in chart["aspects"]:
                PlanetaryAspect.objects.create(
                    natal_chart=nc, planet_1=a["Planet 1"], aspect_type=a["Aspect"],
                    planet_2=a["Planet 2"], orb=float(a["Orb"].replace("°", "")),
                )

            exp = int(np.clip(rng.normal(5.2, 3.4), 0, 22))
            risk = str(rng.choice(risks, p=[0.28, 0.46, 0.26]))
            freq = str(rng.choice(freqs))
            SurveyResponse.objects.create(
                investor=inv, experience_years=exp, investment_type=str(rng.choice(inv_types)),
                trading_frequency=freq, decision_method=str(rng.choice(decisions)),
                horizon="Long-Term" if freq in ["Monthly", "Long-Term"] else "Short-Term",
                risk_tolerance=risk,
                investment_knowledge="Advanced" if exp > 7 else ("Intermediate" if exp > 2 else "Beginner"),
                financial_goals=str(rng.choice(["Wealth Creation", "Retirement", "Passive Income", "Short-Term Gains"])),
                overconfidence=round(float(np.clip(rng.normal(55 if risk == "High" else 44, 14), 10, 95)), 1),
                loss_aversion=round(float(np.clip(rng.normal(66 if risk == "Low" else 48, 15), 10, 95)), 1),
                herd_behavior=round(float(np.clip(rng.normal(50, 16), 10, 95)), 1),
                anchoring=round(float(np.clip(rng.normal(52, 14), 10, 95)), 1),
                confirmation_bias=round(float(np.clip(rng.normal(49, 15), 10, 95)), 1),
                financial_literacy=round(float(np.clip(55 + exp * 2.1 + rng.normal(0, 8), 20, 98)), 1),
                astrology_belief=round(float(np.clip(rng.normal(48, 22), 5, 98)), 1),
            )
            base_ret = {"Low": 9.5, "Medium": 13.8, "High": 16.2}[risk]
            roi = round(float(base_ret + exp * 0.42 + rng.normal(0, 6.8)), 2)
            amt = int(rng.integers(50, 2500)) * 1000
            val = round(amt * (1 + roi / 100.0), 2)
            InvestorPerformance.objects.create(
                investor=inv, investment_amount=amt, current_value=val, profit_loss=round(val - amt, 2),
                roi_pct=roi, sharpe_ratio=round(float(np.clip(0.6 + roi / 25.0 + rng.normal(0, 0.25), -0.5, 2.8)), 2),
                win_rate_pct=round(float(np.clip(50 + roi * 0.6 + rng.normal(0, 6), 25, 88)), 1),
                avg_holding_days=int(np.clip(rng.normal(180 if freq == "Long-Term" else 45, 30), 3, 720)),
                performance_period="12 Months",
                data_source_type="Verified (Demo)" if i <= 35 else "Self-Reported (Demo)",
            )
            Prediction.objects.create(
                experiment=exp_obj, investor=inv, predicted_risk=risk,
                predicted_roi=round(roi * 0.96, 2), feature_summary=f"Exp:{exp}y | Moon:{chart['moon_sign']}",
            )

        ds_nse = DataSource.objects.create(name="NSE India (Demo)", source_type="Exchange", description="Historical NSE equity & index prices")
        ds_bse = DataSource.objects.create(name="BSE India (Demo)", source_type="Exchange", description="Historical BSE Sensex prices")

        stocks_spec = [
            ("NIFTY 50", "NSE Nifty 50 Index", "NSE", ds_nse, 22400.0, 0.009),
            ("SENSEX", "BSE Sensex 30 Index", "BSE", ds_bse, 74000.0, 0.009),
            ("RELIANCE.NS", "Reliance Industries Ltd", "NSE", ds_nse, 2850.0, 0.014),
            ("TCS.NS", "Tata Consultancy Services", "NSE", ds_nse, 3920.0, 0.012),
            ("HDFCBANK.NS", "HDFC Bank Ltd", "NSE", ds_nse, 1640.0, 0.013),
            ("INFY.NS", "Infosys Ltd", "NSE", ds_nse, 1580.0, 0.015),
        ]
        dates = pd.bdate_range(end=date(2026, 12, 17), periods=120)
        for idx, (ticker, name, exch, ds_obj, start_p, vol_s) in enumerate(stocks_spec):
            inst = Instrument.objects.create(ticker=ticker, name=name, exchange=exch)
            r_stock = np.random.default_rng(100 + idx)
            close = start_p * np.exp(np.cumsum(r_stock.normal(0.0005, vol_s, size=120)))
            df_s = pd.DataFrame({"Close": close})
            ema20 = df_s["Close"].ewm(span=20, adjust=False).mean().to_numpy()
            ema50 = df_s["Close"].ewm(span=50, adjust=False).mean().to_numpy()
            delta = df_s["Close"].diff()
            gain = delta.clip(lower=0).rolling(14).mean()
            loss = (-delta.clip(upper=0)).rolling(14).mean()
            rsi = (100 - (100 / (1 + (gain / loss.replace(0, np.nan))))).fillna(50).to_numpy()
            ema12 = df_s["Close"].ewm(span=12, adjust=False).mean()
            ema26 = df_s["Close"].ewm(span=26, adjust=False).mean()
            macd = (ema12 - ema26).to_numpy()
            macd_sig = (ema12 - ema26).ewm(span=9, adjust=False).mean().to_numpy()

            for k, dt in enumerate(dates):
                c = float(round(close[k], 2))
                op = float(round(close[k - 1] if k > 0 else start_p, 2))
                mp = MarketPrice.objects.create(
                    instrument=inst, data_source=ds_obj, date=dt.date(), open_price=op,
                    high_price=round(c * 1.01, 2), low_price=round(c * 0.99, 2),
                    close_price=c, adj_close=round(c * 0.996, 2),
                    volume=int(r_stock.integers(1_200_000, 9_500_000)),
                )
                TechnicalIndicator.objects.create(
                    market_price=mp, ema_20=round(float(ema20[k]), 2), ema_50=round(float(ema50[k]), 2),
                    rsi_14=round(float(rsi[k]), 2), macd=round(float(macd[k]), 2), macd_signal=round(float(macd_sig[k]), 2),
                )

        AstroEvent.objects.create(event_date=date(2026, 12, 10), event_name="Mercury Direct", planet="Mercury", description="Mercury resumes direct motion in Sagittarius.")
        AstroEvent.objects.create(event_date=date(2026, 12, 15), event_name="Full Moon", planet="Moon", description="Full Moon transit in Gemini.")

        for m in [
            ("Model A: Conventional", "XGBoost", "Classification", 0.724, 0.718, 0.720, 0.719, 0.715, None, None, None),
            ("Model B: Astrology-Only", "Random Forest", "Classification", 0.531, 0.520, 0.528, 0.524, 0.518, None, None, None),
            ("Model C: Combined", "XGBoost", "Classification", 0.736, 0.731, 0.734, 0.732, 0.728, None, None, None),
            ("Baseline: Logistic Reg", "Logistic Regression", "Classification", 0.682, 0.675, 0.680, 0.677, 0.671, None, None, None),
            ("Model A: Conventional", "XGBoost Regressor", "Regression", None, None, None, None, None, 4.12, 5.38, 0.61),
            ("Model B: Astrology-Only", "Random Forest", "Regression", None, None, None, None, None, 6.45, 8.04, 0.09),
            ("Model C: Combined", "XGBoost Regressor", "Regression", None, None, None, None, None, 4.04, 5.29, 0.63),
            ("Baseline: Linear Reg", "Linear Regression", "Regression", None, None, None, None, None, 4.58, 5.91, 0.54),
        ]:
            ModelMetric.objects.create(
                experiment=exp_obj, model_name=m[0], algorithm=m[1], task_type=m[2],
                accuracy=m[3], precision=m[4], recall=m[5], f1_score=m[6], cv_mean=m[7],
                mae=m[8], rmse=m[9], r2=m[10],
            )

        for h, meth, stat, pv, ci, res in [
            ("H1: Sun Sign vs. Risk Tolerance", "Chi-Square Test", "χ² = 18.42", 0.6810, "[-0.08, 0.11]", "Not Significant (Fail to Reject H0)"),
            ("H1: Moon Sign Element vs. Trading Frequency", "One-Way ANOVA", "F = 2.14", 0.0960, "[-0.02, 0.19]", "Not Significant (p > 0.05)"),
            ("H1: Experience vs. Annual ROI (%)", "Pearson Correlation", "r = 0.54", 0.0001, "[0.44, 0.63]", "Significant (p < 0.001)"),
            ("H1: Loss Aversion vs. Risk Tolerance", "Spearman Correlation", "ρ = -0.49", 0.0004, "[-0.58, -0.38]", "Significant (p < 0.001)"),
            ("Multiple Regression: Behavioral + Astro -> ROI", "OLS Multiple Regression", "R² = 0.56", 0.0001, "[0.48, 0.64]", "Significant (Experience & Risk)"),
            ("Logistic Regression: High-Risk Classification", "Logistic Regression", "AUC = 0.74", 0.0002, "[0.67, 0.81]", "Significant (Astrology p > 0.05)"),
            ("H1 (Prediction): Combined vs. Conventional CV", "Paired t-test (5-Fold CV)", "t = 1.48", 0.2130, "[-0.01, 0.03]", "Not Significant (Δ +1.2%, p > 0.05)"),
        ]:
            StatisticalTest.objects.create(
                hypothesis_name=h, method=meth, statistic=stat, p_value=pv, confidence_interval=ci, result_summary=res
            )

        self.stdout.write(self.style.SUCCESS("Seeded all 19 proposed tables successfully!"))
