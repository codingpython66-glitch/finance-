from django.contrib import admin
from . import models

for model_name in [
    "AppUser", "Investor", "Consent", "BirthDetail", "SurveyResponse",
    "InvestorPerformance", "Instrument", "DataSource", "MarketPrice",
    "TechnicalIndicator", "NatalChart", "PlanetaryPosition", "PlanetaryAspect",
    "DashaPeriod", "AstroEvent", "ModelExperiment", "ModelMetric",
    "Prediction", "StatisticalTest",
]:
    admin.site.register(getattr(models, model_name))
