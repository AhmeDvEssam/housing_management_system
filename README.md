<div align="center">
  <img src="https://img.shields.io/badge/Django-092E20?style=for-the-badge&logo=django&logoColor=white" />
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white" />
  <img src="https://img.shields.io/badge/Oracle-F80000?style=for-the-badge&logo=oracle&logoColor=white" />
  <h1>🏢 Housing & Bookings Management System</h1>
  <p><i>A robust, high-performance migration and modernization of a large-scale housing & booking platform.</i></p>
</div>

---

## 📌 Overview
Spearheaded the complete architectural modernization of a legacy Oracle-based housing and booking database into a modern **Django & PostgreSQL** web application. Designed and executed a seamless transition strategy that synchronized live operations across both environments with **zero data loss** or system downtime.

## 🚀 Key Highlights & Impact

> *"Shipped critical infrastructure under pressure, untangled legacy data webs, and kept the servers humming."*

- **Live Data Migration Engine (Smart Sync):** 
  Built a resilient synchronization pipeline using Python to continuously port live data (Contracts, Members, Bookings) from Oracle to Django. Engineered algorithms to handle race conditions, overlaps, and data duplication seamlessly.
- **Surgical Database Refactoring:** 
  Wrote advanced Python scripts utilizing 	ransaction.atomic() to map thousands of active bookings from ghost/duplicate units to verified master records dynamically without disrupting live traffic.
- **Strict Data Integrity:** 
  Implemented bulletproof clean() and save() overrides at the ORM model level to enforce complex business rules, auto-generate timestamps, and aggressively prevent booking collisions.
- **Bare-Metal Problem Solving:** 
  Bypassed restrictive Windows Server & IIS execution policies via custom .bat scripts. Solved deep text-encoding corruption (CP1252 vs UTF-8) by engineering dynamic, index-based data parsers for Excel (openpyxl) reporting.

## 📊 Advanced Analytics Dashboard (BI & Revenue Intelligence)

Built a multi-page, Power BI-inspired **Arabic RTL Executive Analytics Dashboard** using **Django REST API + ApexCharts** with interactive cross-filtering, dark/light theming, draggable multi-dimensional filters, dual metric toggling (**Bookings Count vs. Revenue in EGP**), and real-time decomposition analysis.

> *All figures shown below are rendered live from the analytics API across 4 dedicated analytical views.*

### 1. Executive Command Center
High-level KPIs (confirmed revenue, total bookings, payment channels breakdown, top-performing club), embedded compound KPI micro-charts, club performance distribution, and overall booking mix.

![Executive Dashboard — Dark Mode](docs/screenshots/01_executive_dashboard.png)

<details>
<summary><b>View Light Mode Preview</b></summary>
<br />

![Executive Dashboard — Light Mode](docs/screenshots/01_executive_light.png)

</details>

### 2. Guest Segments & Military Regions Deep Dive
Ranked breakdown of guest classifications alongside a detailed horizontal bar analysis of armies and military regions — toggleable between **Revenue (EGP)** and **Bookings Count** with instant cross-filtering.

![Deep Dive Analytics — Revenue Mode](docs/screenshots/02_deep_dive_revenue.png)

<details>
<summary><b>View Bookings Count & Light Mode Previews</b></summary>
<br />

![Deep Dive Analytics — Bookings Count](docs/screenshots/02_deep_dive_bookings.png)
![Deep Dive Analytics — Light Mode](docs/screenshots/02_deep_dive_revenue_light.png)

</details>

### 3. Temporal & Year-over-Year Analysis
Switch between annual revenue/volume comparisons (2023–2026) and a dual-axis monthly trend combining collected revenue columns with booking volume trajectories.

| Annual Comparison (YoY) | Monthly Dual-Axis Trend |
| :---: | :---: |
| ![Annual Comparison](docs/screenshots/03_temporal_annual.png) | ![Monthly Trend](docs/screenshots/03_temporal_monthly.png) |

### 4. Structural Decomposition Tree & Top Units
Interactive Power BI-style decomposition tree tracing performance from **Club → Building → Classification → Floor → Unit**, paired with unit-level RevPAU KPIs and a ranked **Top 10 Performing Units** breakdown.

![Decomposition Tree & Top 10 Units](docs/screenshots/04_decomposition_and_top_units.png)

---

## 🛠️ Tech Stack
| Category | Technologies |
|---|---|
| **Backend** | Python, Django, Django ORM, Django REST Framework |
| **Analytics & BI** | ApexCharts, Power BI-style Decomposition Tree, Interactive Cross-Filtering |
| **Databases** | PostgreSQL, Oracle DB |
| **Data Processing** | openpyxl, pandas, oracledb |
| **Infrastructure** | Windows Server, Waitress, NGINX, IIS, PowerShell, Batch Scripts |

## 💡 Technical Challenges Overcome
1. **The Overlapping Bookings Conundrum:** Implemented complex Django QuerySet logic to detect and reject any manual or automated booking that overlapped with existing reservation dates down to the exact check-in/check-out boundaries.
2. **Arabic Encoding in Production:** Fixed silent failures on Windows servers where Arabic column headers in Excel logs were mangled by system encodings, switching the architecture to rely on raw numeric indices.
3. **Safe Multi-System Sync:** Ensured that deleting corrupted data on the new system automatically re-assigned foreign keys (bookings) to the correct master records before executing cascading deletions.

---
<div align="center">
  <i>Built to handle real-world chaos elegantly. Ready for the next big challenge. 🚀</i>
</div>
