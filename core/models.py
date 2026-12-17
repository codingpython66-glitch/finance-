"""Exact 19-Table Database Schema for Interlinking Astrology and Finance."""

from django.contrib.auth.models import User
from django.db import models


# 1. app_users
class AppUser(models.Model):
    ROLE_CHOICES = [("ADMIN", "Admin"), ("INVESTOR", "Investor")]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="app_user")
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default="INVESTOR")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "app_users"

    def __str__(self) -> str:
        return f"{self.user.username} ({self.role})"


# 2. investors
class Investor(models.Model):
    app_user = models.OneToOneField(AppUser, on_delete=models.CASCADE, related_name="investor")
    investor_id = models.CharField(max_length=20, unique=True)
    participant_code = models.CharField(max_length=30, unique=True)
    full_name = models.CharField(max_length=120)
    gender = models.CharField(max_length=20, default="Male")
    age = models.PositiveIntegerField(default=28)
    education_level = models.CharField(max_length=50, default="Bachelor's")
    income_group = models.CharField(max_length=50, default="₹5L – ₹12L")
    investor_status = models.CharField(max_length=30, default="Verified")
    registration_date = models.DateField(auto_now_add=True)

    class Meta:
        db_table = "investors"

    def __str__(self) -> str:
        return f"{self.investor_id} - {self.full_name}"


# 3. consents
class Consent(models.Model):
    investor = models.OneToOneField(Investor, on_delete=models.CASCADE, related_name="consent")
    is_consented = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "consents"


# 4. birth_details
class BirthDetail(models.Model):
    investor = models.OneToOneField(Investor, on_delete=models.CASCADE, related_name="birth_details")
    date_of_birth = models.DateField()
    time_of_birth = models.TimeField()
    birth_place = models.CharField(max_length=100)
    latitude = models.FloatField(default=23.0225)
    longitude = models.FloatField(default=72.5714)
    timezone = models.CharField(max_length=60, default="Asia/Kolkata (UTC+05:30)")
    birth_time_accuracy = models.CharField(max_length=40, default="Exact (Hospital Record)")

    class Meta:
        db_table = "birth_details"


# 5. survey_responses
class SurveyResponse(models.Model):
    investor = models.OneToOneField(Investor, on_delete=models.CASCADE, related_name="survey")
    experience_years = models.PositiveIntegerField(default=3)
    investment_type = models.CharField(max_length=40, default="Equity")
    trading_frequency = models.CharField(max_length=30, default="Weekly")
    decision_method = models.CharField(max_length=40, default="Fundamental")
    horizon = models.CharField(max_length=20, default="Long-Term")
    risk_tolerance = models.CharField(max_length=15, default="Medium")
    investment_knowledge = models.CharField(max_length=25, default="Intermediate")
    financial_goals = models.CharField(max_length=50, default="Wealth Creation")
    overconfidence = models.FloatField(default=50.0)
    loss_aversion = models.FloatField(default=50.0)
    herd_behavior = models.FloatField(default=50.0)
    anchoring = models.FloatField(default=50.0)
    confirmation_bias = models.FloatField(default=50.0)
    financial_literacy = models.FloatField(default=65.0)
    astrology_belief = models.FloatField(default=45.0)

    class Meta:
        db_table = "survey_responses"


# 6. investor_performance
class InvestorPerformance(models.Model):
    investor = models.OneToOneField(Investor, on_delete=models.CASCADE, related_name="performance")
    investment_amount = models.FloatField(default=500000.0)
    current_value = models.FloatField(default=560000.0)
    profit_loss = models.FloatField(default=60000.0)
    roi_pct = models.FloatField(default=12.0)
    sharpe_ratio = models.FloatField(default=1.15)
    win_rate_pct = models.FloatField(default=58.0)
    avg_holding_days = models.PositiveIntegerField(default=90)
    performance_period = models.CharField(max_length=30, default="12 Months")
    data_source_type = models.CharField(max_length=30, default="Self-Reported (Demo)")

    class Meta:
        db_table = "investor_performance"


# 7. instruments
class Instrument(models.Model):
    ticker = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=80)
    exchange = models.CharField(max_length=10, default="NSE")

    class Meta:
        db_table = "instruments"


# 8. data_sources
class DataSource(models.Model):
    name = models.CharField(max_length=60, unique=True)
    source_type = models.CharField(max_length=30)
    description = models.CharField(max_length=160)

    class Meta:
        db_table = "data_sources"


# 9. market_prices
class MarketPrice(models.Model):
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE, related_name="prices")
    data_source = models.ForeignKey(DataSource, on_delete=models.SET_NULL, null=True)
    date = models.DateField()
    open_price = models.FloatField()
    high_price = models.FloatField()
    low_price = models.FloatField()
    close_price = models.FloatField()
    adj_close = models.FloatField()
    volume = models.BigIntegerField()

    class Meta:
        db_table = "market_prices"
        unique_together = ("instrument", "date")


# 10. technical_indicators
class TechnicalIndicator(models.Model):
    market_price = models.OneToOneField(MarketPrice, on_delete=models.CASCADE, related_name="indicators")
    ema_20 = models.FloatField()
    ema_50 = models.FloatField()
    rsi_14 = models.FloatField()
    macd = models.FloatField()
    macd_signal = models.FloatField()

    class Meta:
        db_table = "technical_indicators"


# 11. natal_charts
class NatalChart(models.Model):
    investor = models.OneToOneField(Investor, on_delete=models.CASCADE, related_name="natal_chart")
    zodiac_system = models.CharField(max_length=40, default="Vedic (Sidereal - Lahiri)")
    ascendant = models.CharField(max_length=20)
    asc_degree = models.FloatField(default=0.0)
    sun_sign = models.CharField(max_length=20)
    sun_degree = models.FloatField(default=0.0)
    moon_sign = models.CharField(max_length=20)
    moon_degree = models.FloatField(default=0.0)
    generated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "natal_charts"


# 12. planetary_positions
class PlanetaryPosition(models.Model):
    natal_chart = models.ForeignKey(NatalChart, on_delete=models.CASCADE, related_name="planets")
    planet = models.CharField(max_length=20)
    sign = models.CharField(max_length=20)
    element = models.CharField(max_length=15)
    degree = models.FloatField()
    house = models.PositiveSmallIntegerField()
    is_retrograde = models.BooleanField(default=False)
    strength = models.FloatField(default=50.0)

    class Meta:
        db_table = "planetary_positions"


# 13. planetary_aspects
class PlanetaryAspect(models.Model):
    natal_chart = models.ForeignKey(NatalChart, on_delete=models.CASCADE, related_name="aspects")
    planet_1 = models.CharField(max_length=20)
    aspect_type = models.CharField(max_length=25)
    planet_2 = models.CharField(max_length=20)
    orb = models.FloatField()

    class Meta:
        db_table = "planetary_aspects"


# 14. dasha_periods
class DashaPeriod(models.Model):
    natal_chart = models.ForeignKey(NatalChart, on_delete=models.CASCADE, related_name="dashas")
    mahadasha = models.CharField(max_length=20)
    antardasha = models.CharField(max_length=20)
    is_current = models.BooleanField(default=True)

    class Meta:
        db_table = "dasha_periods"


# 15. astro_events
class AstroEvent(models.Model):
    event_date = models.DateField()
    event_name = models.CharField(max_length=100)
    planet = models.CharField(max_length=25)
    description = models.CharField(max_length=180)

    class Meta:
        db_table = "astro_events"


# 16. model_experiments
class ModelExperiment(models.Model):
    name = models.CharField(max_length=120)
    dataset_scope = models.CharField(max_length=80)
    feature_groups = models.CharField(max_length=120)
    split_strategy = models.CharField(max_length=40, default="80/20 + 5-Fold CV")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "model_experiments"


# 17. model_metrics
class ModelMetric(models.Model):
    experiment = models.ForeignKey(ModelExperiment, on_delete=models.CASCADE, related_name="metrics")
    model_name = models.CharField(max_length=60)
    algorithm = models.CharField(max_length=50)
    task_type = models.CharField(max_length=20)
    accuracy = models.FloatField(null=True, blank=True)
    precision = models.FloatField(null=True, blank=True)
    recall = models.FloatField(null=True, blank=True)
    f1_score = models.FloatField(null=True, blank=True)
    cv_mean = models.FloatField(null=True, blank=True)
    mae = models.FloatField(null=True, blank=True)
    rmse = models.FloatField(null=True, blank=True)
    r2 = models.FloatField(null=True, blank=True)

    class Meta:
        db_table = "model_metrics"


# 18. predictions
class Prediction(models.Model):
    experiment = models.ForeignKey(ModelExperiment, on_delete=models.CASCADE, related_name="predictions")
    investor = models.ForeignKey(Investor, on_delete=models.CASCADE, related_name="predictions")
    predicted_risk = models.CharField(max_length=20)
    predicted_roi = models.FloatField()
    feature_summary = models.CharField(max_length=160)

    class Meta:
        db_table = "predictions"


# 19. statistical_tests
class StatisticalTest(models.Model):
    hypothesis_name = models.CharField(max_length=120)
    method = models.CharField(max_length=50)
    statistic = models.CharField(max_length=40)
    p_value = models.FloatField()
    confidence_interval = models.CharField(max_length=40)
    result_summary = models.CharField(max_length=120)

    class Meta:
        db_table = "statistical_tests"
