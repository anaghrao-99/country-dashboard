"""World Bank WDI source specifications and transparent indicator transformations."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Indicator:
    code: str
    title: str
    category: str
    unit: str
    description: str
    transform: str = "none"
    interpretation: str = ""

INDICATORS = [
    Indicator("NY.GDP.MKTP.KD.ZG", "Real GDP growth", "Growth", "% YoY", "Annual percentage growth of real GDP; year-over-year comparison is provided by the source.", "none", "Higher means faster real output growth."),
    Indicator("NV.IND.TOTL.KD.ZG", "Industrial activity", "Growth", "% YoY", "Annual real growth of industry value added, including construction.", "none", "Volatility can reflect cyclical demand and investment."),
    Indicator("NV.IND.MANF.KD.ZG", "Manufacturing output", "Growth", "% YoY", "Annual real growth of manufacturing value added.", "none", "A measure of industrial depth and performance."),
    Indicator("FP.CPI.TOTL.ZG", "Consumer inflation", "Inflation & Rates", "% YoY", "Annual inflation in the consumer price index; source supplies year-on-year change.", "none", "Higher inflation may pressure purchasing power."),
    Indicator("FR.INR.LEND", "Lending interest rate", "Inflation & Rates", "% p.a.", "Interest rate charged by banks on loans, as defined by the source. Not the RBI policy repo rate.", "pp_change", "Year-over-year comparison uses percentage-point change, not percent growth."),
    Indicator("PA.NUS.FCRF", "USD/INR exchange rate", "External Sector", "INR per USD", "Official annual-average exchange rate: Indian rupees required to buy one US dollar.", "yoy", "Positive YoY percent change means INR depreciation against USD."),
    Indicator("FI.RES.TOTL.CD", "FX reserves", "External Sector", "USD billions", "Total reserves, including gold, converted from source US dollars to US$ billions.", "yoy", "Positive YoY change implies a larger reserve stock in USD."),
    Indicator("BN.CAB.XOKA.GD.ZS", "Current account balance", "External Sector", "% GDP", "Net current-account balance as a percentage of GDP.", "pp_change", "Negative values denote a current-account deficit; YoY difference shown in percentage points."),
]
BY_CODE={i.code:i for i in INDICATORS}
CATEGORIES=["Growth", "Inflation & Rates", "External Sector"]
COUNTRY="IND"
START_YEAR=2000
SOURCE_BASE="https://api.worldbank.org/v2/country/IND/indicator/"

def source_url(code):
    return f"https://data.worldbank.org/indicator/{code}?locations=IN"

def api_url(code):
    return f"{SOURCE_BASE}{code}?format=json&per_page=500&date={START_YEAR}:2100"
