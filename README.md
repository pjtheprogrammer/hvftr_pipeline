# Modern Transactional Analytics Platform (Postgres → Snowflake → dbt)

An end-to-end data platform engineered to ingest, transform, and analyze high-throughput banking and transactional logs. The system replicates data from an operational PostgreSQL environment into a Snowflake data warehouse via a custom, robust Python ETL layer, applies transformation models using dbt, and structures critical operational metrics for executive-level risk tracking and cohort behavioral analysis.

The architecture processes **14,000+ active users** and **52,000+ transaction records**, explicitly handling real-world pipeline challenges like schema mismatches, type-binding anomalies, and network constraints.

---

## Architecture Overview

```
[ PostgreSQL (OLTP) ] 
       │
       ▼  (Python ETL Engine)
[ Data Type Sanitization & Memory Alignment via NumPy/Pandas ]
       │
       ▼  (SQL-Level Batched Appending)
[ Snowflake Landing Layer (Raw Schema) ]
       │
       ▼  (dbt Transformations & Incremental Merging)
[ Snowflake Operational Layer (Analytical Marts) ]
```

### Core Components
* **Source Database:** PostgreSQL hosting relational transactional ledgers.
* **Ingestion Layer:** Python ETL framework leveraging Pandas and NumPy for rigorous type enforcement.
* **Storage & Compute:** Snowflake Data Cloud running isolated multi-cluster warehouses.
* **Transformation & Analytics:** dbt (Data Build Tool) implementing incremental strategies, historical window logic, and surrogate key generation.

---

## Defensive Engineering & Design Decisions

### 1. Bypassing High-Level Wrappers for SQL-Level Resilience
When deploying the ingestion framework, high-level abstractions like `write_pandas` encountered network blockades and 403 errors during multi-part S3 staging uploads due to restricted environment rules. 
* **The Fix:** The engine was re-engineered to drop down to explicit SQL-level batched execution. This completely bypassed the staging wrapper bottlenecks, enabling direct, high-speed appending without sacrificing data volume.

### 2. NumPy Alignment & Type-Binding Resolution
During data serialization, standard `datetime.now()` timestamps created unbound objects within raw arrays, throwing schema evaluation errors inside the Snowflake database binder.
* **The Fix:** Implemented deep string-formatting (`strftime`) serialization on all dynamic tracking timestamps (`SYNCED_AT`), ensuring perfect physical type alignment before the data payloads hit the database drivers.

### 3. Chronological Integrity Constraints
Designed validation checks to prevent temporal paradoxes within generated mock streams (e.g., ensuring a user's transaction timestamp can never precede their account creation timestamp), guaranteeing data quality right at the landing boundary.

---

## Analytical & Core Marts (dbt Layer)

The transformation layer skips basic aggregates to compute complex behavioral and financial security metrics across two specialized core models:

### 1. Risk Layer: Velocity & Liquidity Stress (`fct_user_velocity_risks.sql`)
This model continuously evaluates transactional speed and capital outflow to catch potential exploit patterns, security breaches, and localized liquidity crunches.

* **Business Objectives:**
  * **Fraud/Exploit Interception:** Measures the exact duration between a user's consecutive actions (`SECONDS_SINCE_LAST_TX`). If a withdrawal takes place within 10 seconds of a previous event, it triggers an automated `IS_VELOCITY_BURST` flag to uncover bot-driven account drains.
  * **Liquidity Monitoring:** Calculates a `ROLLING_7D_VOLUME` frame per user to measure short-term capital withdrawal stress, allowing treasury leads to ensure stable asset reserves.
  * **Dynamic Auditing:** Sections transaction volumes dynamically into clear profiles (`Critical`, `Medium`, and `Low` risk tiers) based on the customer's baseline risk score to help compliance teams prioritize audit queues.

### 2. Behavioral Layer: User Retention & Cohort Degradation (`mart_monthly_cohorts.sql`)
This model tracks structural user engagement and account stickiness to determine financial product adoption over time.

* **Business Objectives:**
  * **Time-to-First-Value (TTFV):** Monitors the operational lag between initial account registration and the customer's first successful deposit or financial transaction.
  * **Active Lifespan Modeling:** Analyzes the active gap (in days) between an individual's historical onboarding window and their latest transaction to measure true customer lifetime engagement.
  * **Cohort Liquidity Contribution:** Aggregates overall volume and total active users grouped by registration month and regional baseline (`COUNTRY`) to identify decay or value trends across specific user generations.

---

## Getting Started

### Prerequisites
* Python 3.10+
* Local or Cloud PostgreSQL Instance
* Snowflake Account with `ACCOUNTADMIN` or designated transformer role access
* dbt Core installed via pip

### Environment Configuration
1. Clone the repository and configure your Python virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Configure your global dbt connection settings in your local directory (`~/.dbt/profiles.yml`):
   ```yaml
   hvftr_pipeline:
     target: dev
     outputs:
       dev:
         type: snowflake
         account: <your_snowflake_account>
         user: <your_username>
         password: <your_password>
         role: transformer_role
         warehouse: BANKING_WH
         database: HVFTR_PIPELINE
         schema: OPERATIONAL
   ```

### Running the Pipeline
1. Execute the Python extraction script to load raw transactional records into the Snowflake target schema:
   ```bash
   python scripts/extract_and_load.py
   ```
2. Run your dbt models to compile the advanced analytical views and incremental fact tables:
   ```bash
   dbt run
   ```

---

## Roadmap & Next Up
* [ ] **Pipeline Orchestration:** Integrating a decoupled orchestration engine (Dagster / Airflow) to convert separate execution scripts into an automated, self-healing, asset-based Directed Acyclic Graph (DAG).
* [ ] **Incremental Delta Engine:** Refactoring the ingestion script to dynamically lookup the target system's current maximum `SYNCED_AT` value to transition the extraction from full tables into resource-optimized incremental loads.