import sqlite3, os
from pathlib import Path

DB_PATH = Path(__file__).parent / "customers.db"

CUSTOMERS = [
    (1,"Ema Johnson","ema@email.com","2022-03-15","Premium"),
    (2,"James Carter","james@email.com","2021-07-22","Standard"),
    (3,"Priya Sharma","priya@email.com","2023-01-10","Premium"),
    (4,"Liam O'Brien","liam@email.com","2020-11-05","Basic"),
    (5,"Sofia Martinez","sofia@email.com","2022-09-30","Standard"),
    (6,"Chen Wei","chen@email.com","2023-05-18","Premium"),
    (7,"Amara Diallo","amara@email.com","2021-04-02","Basic"),
    (8,"Noah Williams","noah@email.com","2022-12-25","Standard"),
]

TICKETS = [
    (1,1,"Refund Request","Customer requested refund for order #4521","Resolved","2024-01-10"),
    (2,1,"Login Issue","Unable to log in after password reset","Resolved","2024-02-14"),
    (3,1,"Billing Dispute","Charged twice for subscription renewal","Closed","2024-03-20"),
    (4,2,"Shipping Delay","Order #7823 not delivered after 10 days","Open","2024-04-05"),
    (5,2,"Product Defect","Received damaged item, requesting replacement","In Progress","2024-04-18"),
    (6,3,"Account Upgrade","Wants to upgrade from Standard to Premium","Resolved","2024-02-28"),
    (7,3,"Feature Request","Requesting dark mode for mobile app","Open","2024-05-01"),
    (8,4,"Password Reset","Locked out after 5 failed attempts","Resolved","2024-01-25"),
    (9,5,"Invoice Missing","Did not receive invoice for last month","Resolved","2024-03-15"),
    (10,5,"Cancellation Request","Wants to cancel subscription","Closed","2024-04-30"),
    (11,6,"API Integration Issue","API key returning 401 errors","In Progress","2024-05-10"),
    (12,7,"Refund Request","Refund for duplicate purchase order #9901","Open","2024-05-20"),
    (13,8,"Technical Support","App crashes on iOS 17 when uploading files","In Progress","2024-05-22"),
    (14,1,"Service Outage Report","Could not access portal for 2 hours on May 15","Closed","2024-05-16"),
]

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()
cur.execute("CREATE TABLE IF NOT EXISTS customers (id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, joined_date TEXT, tier TEXT)")
cur.execute("CREATE TABLE IF NOT EXISTS support_tickets (id INTEGER PRIMARY KEY, customer_id INTEGER, title TEXT, description TEXT, status TEXT, created_date TEXT)")
cur.executemany("INSERT OR REPLACE INTO customers VALUES (?,?,?,?,?)", CUSTOMERS)
cur.executemany("INSERT OR REPLACE INTO support_tickets VALUES (?,?,?,?,?,?)", TICKETS)
conn.commit(); conn.close()
print(f"Database seeded at {DB_PATH}")
