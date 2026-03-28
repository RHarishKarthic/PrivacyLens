import sqlite3
import json
import hashlib
import time

DB_FILE = "privacylens.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    # Cache for Rules
    c.execute('''CREATE TABLE IF NOT EXISTS rules_cache (
                    url_domain TEXT PRIMARY KEY,
                    dom_hash TEXT,
                    prefs_hash TEXT,
                    rule_json TEXT,
                    timestamp REAL
                )''')
    # Cache for Policy Analysis
    c.execute('''CREATE TABLE IF NOT EXISTS policy_cache (
                    url_domain TEXT PRIMARY KEY,
                    policy_hash TEXT,
                    analysis_json TEXT,
                    timestamp REAL
                )''')
    # Cache for Terms and Conditions Analysis
    c.execute('''CREATE TABLE IF NOT EXISTS terms_cache (
                    url_domain TEXT PRIMARY KEY,
                    terms_hash TEXT,
                    analysis_json TEXT,
                    timestamp REAL
                )''')
    conn.commit()
    conn.close()

def _get_hash(data: str) -> str:
    return hashlib.sha256(data.encode('utf-8')).hexdigest()

def get_cached_rule(domain: str, dom_str: str, prefs_str: str):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    dom_hash = _get_hash(dom_str)
    prefs_hash = _get_hash(prefs_str)
    
    c.execute("SELECT rule_json, dom_hash, prefs_hash FROM rules_cache WHERE url_domain=?", (domain,))
    row = c.fetchone()
    conn.close()
    
    if row:
        stored_rule, stored_dom_hash, stored_prefs_hash = row
        # We check hashes to ensure the site hasn't changed significantly or prefs haven't changed
        if stored_dom_hash == dom_hash and stored_prefs_hash == prefs_hash:
            return json.loads(stored_rule)
    return None

def save_cached_rule(domain: str, dom_str: str, prefs_str: str, rule_data: dict):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    dom_hash = _get_hash(dom_str)
    prefs_hash = _get_hash(prefs_str)
    rule_json = json.dumps(rule_data)
    
    c.execute('''INSERT OR REPLACE INTO rules_cache (url_domain, dom_hash, prefs_hash, rule_json, timestamp)
                 VALUES (?, ?, ?, ?, ?)''', 
                 (domain, dom_hash, prefs_hash, rule_json, time.time()))
    conn.commit()
    conn.close()

def get_cached_policy(domain: str, text: str):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    text_hash = _get_hash(text)
    
    c.execute("SELECT analysis_json, policy_hash FROM policy_cache WHERE url_domain=?", (domain,))
    row = c.fetchone()
    conn.close()
    
    if row:
        stored_json, stored_hash = row
        if stored_hash == text_hash:
            return json.loads(stored_json)
    return None

def save_cached_policy(domain: str, text: str, analysis_data: dict):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    text_hash = _get_hash(text)
    analysis_json = json.dumps(analysis_data)
    
    c.execute('''INSERT OR REPLACE INTO policy_cache (url_domain, policy_hash, analysis_json, timestamp)
                 VALUES (?, ?, ?, ?)''', 
                 (domain, text_hash, analysis_json, time.time()))
    conn.commit()
    conn.close()

def get_cached_terms(domain: str, text: str):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    text_hash = _get_hash(text)
    
    c.execute("SELECT analysis_json, terms_hash FROM terms_cache WHERE url_domain=?", (domain,))
    row = c.fetchone()
    conn.close()
    
    if row:
        stored_json, stored_hash = row
        if stored_hash == text_hash:
            return json.loads(stored_json)
    return None

def save_cached_terms(domain: str, text: str, analysis_data: dict):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    text_hash = _get_hash(text)
    analysis_json = json.dumps(analysis_data)
    
    c.execute('''INSERT OR REPLACE INTO terms_cache (url_domain, terms_hash, analysis_json, timestamp)
                 VALUES (?, ?, ?, ?)''', 
                 (domain, text_hash, analysis_json, time.time()))
    conn.commit()
    conn.close()

