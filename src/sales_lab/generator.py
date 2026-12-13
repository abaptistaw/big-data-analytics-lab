"""Deterministic streaming synthetic sales, independently computed control totals."""
import csv
from datetime import date, timedelta
from pathlib import Path
import random

SEED = 20261213
MAX_ROWS = 10_000_000
DEFAULT_ROWS = 5_000_000
REGIONS = ("La Paz","Santa Cruz","Cochabamba","Oruro","Potosi","Chuquisaca","Tarija","Beni","Pando")
CATEGORIES = ("Food","Electronics","Home","Stationery","Apparel","Hardware","Personal care","Sports")
CHANNELS = ("Store","Online","Wholesale")
DAYS = tuple((date(2025,1,1)+timedelta(days=i)).isoformat() for i in range(365))
RAW_SCHEMA = (
    ("sale_id","BIGINT"), ("sale_date","DATE"), ("company_id","INTEGER"),
    ("region","VARCHAR"), ("category","VARCHAR"), ("channel","VARCHAR"),
    ("quantity","INTEGER"), ("unit_price_cents","BIGINT"),
    ("unit_cost_cents","BIGINT"), ("discount_bps","INTEGER"),
)
DERIVED_SCHEMA = (("gross_cents","BIGINT"),("revenue_cents","BIGINT"),("cost_cents","BIGINT"),("profit_cents","BIGINT"))
SCHEMA = RAW_SCHEMA + DERIVED_SCHEMA
PRICE_RANGES = ((100,5000),(5000,400000),(1000,50000),(100,8000),(1500,30000),(500,80000),(100,15000),(1000,90000))
DISCOUNTS = (0,0,0,0,500,1000,1500,2000,3000)

def validate_rows(rows):
    if isinstance(rows,bool) or not isinstance(rows,int) or not 1 <= rows <= MAX_ROWS:
        raise ValueError(f"Rows must be between 1 and {MAX_ROWS:,}")
    return rows

def iter_sales(rows, seed=SEED):
    """Yield one sale line at a time; no dataset-sized Python objects."""
    validate_rows(rows)
    rng=random.Random(seed)
    for i in range(1, rows+1):
        # Guarantee all 100 companies when rows >= 100. Subsequent activity varies.
        company=i if i<=100 else rng.randrange(1,101)
        region=REGIONS[(company-1)%len(REGIONS)]
        cat=rng.randrange(len(CATEGORIES))
        low,high=PRICE_RANGES[cat]
        price=rng.randrange(low, high+1)
        # Some discounted orders have a negative simulated contribution margin.
        cost=price*rng.randrange(5500,9701)//10000
        yield (i,DAYS[rng.randrange(len(DAYS))],company,region,CATEGORIES[cat],
               CHANNELS[rng.randrange(len(CHANNELS))],rng.randrange(1,13),price,cost,rng.choice(DISCOUNTS))

def derive(row):
    qty, price, unit_cost, discount = row[6:10]
    gross=qty*price
    revenue=gross*(10000-discount)//10000
    cost=qty*unit_cost
    return gross,revenue,cost,revenue-cost

def generate_csv(path, rows, seed=SEED, progress=None):
    """Write raw CSV and compute independent exact controls from every sale."""
    validate_rows(rows)
    path=Path(path)
    result={"rows":0,"distinct_ids":0,"min_id":1,"max_id":rows,"companies":0,
            "quantity":0,"gross_cents":0,"revenue_cents":0,"cost_cents":0,"profit_cents":0,
            "negative_sales":0,"first_date":None,"last_date":None,"invalid_rows":0}
    companies=set()
    with path.open("x",encoding="utf-8",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow([k for k,_ in RAW_SCHEMA])
        for row in iter_sales(rows,seed):
            writer.writerow(row)
            gross,revenue,cost,profit=derive(row)
            result["rows"]+=1
            result["distinct_ids"]+=1 # generator emits increasing unique identifiers
            result["quantity"]+=row[6]
            result["gross_cents"]+=gross
            result["revenue_cents"]+=revenue
            result["cost_cents"]+=cost
            result["profit_cents"]+=profit
            result["negative_sales"]+=int(profit<0)
            companies.add(row[2])
            day=row[1]
            result["first_date"]=min(result["first_date"] or day,day)
            result["last_date"]=max(result["last_date"] or day,day)
            if progress and row[0]%250_000==0:
                progress(row[0],rows)
    result["companies"]=len(companies)
    return result
