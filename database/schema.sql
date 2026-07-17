CREATE TABLE IF NOT EXISTS user_profile(
    id INTEGER PRIMARY KEY,
    name TEXT,
    company TEXT,
    role TEXT,
    goals TEXT,
    preferences TEXT
);

CREATE TABLE IF NOT EXISTS memories(
    id INTEGER PRIMARY KEY,
    memory_type TEXT,
    content TEXT,
    importance INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS daily_logs(
    id INTEGER PRIMARY KEY,
    log_date TEXT,
    summary TEXT
);

CREATE TABLE IF NOT EXISTS projects(
    id INTEGER PRIMARY KEY,
    project_name TEXT,
    status TEXT,
    description TEXT
);

CREATE TABLE IF NOT EXISTS habits(
    id INTEGER PRIMARY KEY,
    habit_name TEXT,
    frequency TEXT,
    last_seen TEXT
);

CREATE TABLE IF NOT EXISTS tasks(
    id INTEGER PRIMARY KEY,
    task TEXT,
    status TEXT,
    priority INTEGER
);

CREATE TABLE IF NOT EXISTS graph_nodes(
    id INTEGER PRIMARY KEY,
    label TEXT NOT NULL,
    kind TEXT NOT NULL,
    properties TEXT NOT NULL DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(label, kind)
);

CREATE TABLE IF NOT EXISTS graph_edges(
    id INTEGER PRIMARY KEY,
    source_id INTEGER NOT NULL,
    relation TEXT NOT NULL,
    target_id INTEGER NOT NULL,
    properties TEXT NOT NULL DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source_id, relation, target_id),
    FOREIGN KEY(source_id) REFERENCES graph_nodes(id),
    FOREIGN KEY(target_id) REFERENCES graph_nodes(id)
);

CREATE TABLE IF NOT EXISTS project_events(
    id INTEGER PRIMARY KEY,
    project TEXT NOT NULL,
    event_type TEXT NOT NULL,
    summary TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS capability_events(
    id INTEGER PRIMARY KEY,
    capability TEXT NOT NULL,
    action TEXT NOT NULL,
    status TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
