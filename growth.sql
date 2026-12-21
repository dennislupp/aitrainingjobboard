CREATE TABLE IF NOT EXISTS clicks(day TEXT, company TEXT, source TEXT, total INTEGER DEFAULT 1, PRIMARY KEY(day,company,source));
CREATE TABLE IF NOT EXISTS requests(email TEXT PRIMARY KEY, token TEXT UNIQUE, prefs TEXT, created INTEGER);
CREATE TABLE IF NOT EXISTS subscribers(email TEXT PRIMARY KEY, token TEXT UNIQUE, prefs TEXT, last TEXT);
