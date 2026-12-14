# NCAA Scouting Platform

## 1. Project Overview

A Python-based NCAA Division I men's basketball scouting and analytics application.

The platform collects and stores basketball data, analyzes player and team performance, identifies emerging prospects, and supports evidence-based player evaluation.

The current development focus is historical and live NCAA Division I data, statistical analysis, and prospect discovery.

## 2. Technology Stack

- **Python:** 3.14.7
- **Streamlit:** 1.68.0
- **Pandas:** 3.1.2
- **Requests:** 2.34.2
- **Database:** SQLite
- **Data source:** ESPN APIs

Install the project's direct dependencies with:

```powershell
python -m pip install -r requirements.txt
```

## 3. Project Structure

```text
NCAA Scouting/
│
├── app.py
├── live_collector.py
├── requirements.txt
│
├── analytics/
├── collectors/
├── database/
├── data/
├── scouting/
│
├── scripts/
│   ├── audits/
│   ├── backfills/
│   ├── diagnostics/
│   └── maintenance/
│
├── tests/
├── docs/
│   └── reports/
├── exports/
├── Reports/
├── backups/
├── archive/
└── .venv/
```

### Directory Responsibilities

- `analytics/` — Statistical analysis, prospect detection, player development, role development, and contextual intelligence.
- `collectors/` — ESPN data collection, game information, player statistics, and play-by-play extraction.
- `database/` — Database connections, schemas, and database operations.
- `data/` — Historical and operational SQLite databases and configuration files.
- `scouting/` — Player evaluation and scouting report generation.
- `scripts/` — Backfills, audits, diagnostics, and maintenance utilities.
- `tests/` — Automated and targeted verification scripts.
- `docs/` — Technical documentation and engineering reports.
- `Reports/` — Scouting deliverables.
- `exports/` — Exported datasets and other generated files.
- `backups/` — Database and project backups.
- `archive/` — Retired and legacy code.
- `.venv/` — Local Python virtual environment.

## 4. Main Application Components

### Application
`app.py` is the main Streamlit application entry point.

### Live Data Collection
`live_collector.py` coordinates live game monitoring and collection.

### Analytics
The analytics layer includes:

- Player statistical analysis
- Rolling performance trends
- Prospect detection
- Recent-form analysis
- Player development evaluation
- Role development
- Contextual intelligence

### Scouting
The scouting layer generates structured player evaluations and reports.

### Database
SQLite stores historical games, players, teams, player-game statistics, play-by-play events, and live snapshots.

## 5. Data Principles

- Division I is the current competition scope.
- Historical and live records must remain distinguishable.
- Player identity should remain separate from team membership.
- Missing information must not automatically be interpreted as zero.
- Did-not-play records must be distinguished from played games.
- Data-source attribution should be preserved.
- Statistical conclusions must reflect the available sample.

ESPN data is currently used for development and internal analysis. Commercial use requires appropriate data rights and licensing.

## 6. Development Standards

- Preserve existing working functionality.
- Prefer small, targeted code changes.
- Inspect existing implementations before modifying them.
- Avoid unnecessary dependencies.
- Keep database changes controlled and backed up.
- Do not delete historical records to resolve analytical inconsistencies.
- Separate verified data from inferred conclusions.
- Document significant architectural and database changes.

## 7. Testing and Validation

Tests are maintained in `tests/`.

Validation should cover relevant functionality after changes, including:

- Data extraction and completeness
- Player-game record consistency
- Did-not-play handling
- Rolling statistical calculations
- Historical database integrity
- Prospect detection logic

Previously validated components should not be repeatedly retested unless relevant code, dependencies, configuration, database paths, or project organization changes.

## 8. Current Development Objective

Build a reliable NCAA Division I basketball scouting and analytics system that transforms historical and live basketball data into useful player evaluations and prospect discoveries.

The current implementation is the foundation for future expansion.
