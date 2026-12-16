# Automated Expense Intelligence System (OCR + Apple Shortcuts + Raspberry Pi)

An end-to-end **AI-powered expense tracking system** that converts **UPI transaction screenshots into structured financial insights and dashboards** — with **0 operational cost**, **high OCR accuracy**, and **fully local infrastructure**.

This project was built to solve a real problem: **tracking user's construction business expenses automatically.**

Instead of manually logging transactions, this system **extracts financial data directly from payment screenshots and converts them into dashboards.**

---

# The Problem

Small businesses often struggle with expense tracking because:

- Transactions happen across **UPI apps (PhonePe, GPay, bank transfers)**
- Records exist only as **screenshots**
- Manual entry into spreadsheets is **time-consuming**
- There is **no real-time financial visibility**

The key challenge:

> **How can we convert raw transaction screenshots into structured expense intelligence automatically?**

---

# Problem Solving Approach

I approached the problem by breaking it into three key questions.

---

## 1. How can I collect all transactions in one place?

### Observation
100% of transactions were done **digitally**, and about **90% through UPI (PhonePe)**.

### Solution
Instead of building a complex banking integration system, I leveraged **human workflow + automation**.

**Process**

1. User sends transaction screenshots to a **WhatsApp group**
2. The images automatically appear in the **WhatsApp images folder on my iPhone**
3. **Apple Shortcuts** continuously scans this folder

This became the **input ingestion system**.

---

## 2.How can I understand WHY a transaction happened?

UPI receipts only contain:

- Receiver name
- Amount
- Transaction ID
- Date

But they don't explain **business context**.

### Solution: Transaction Nomenclature

I designed a simple naming format for user to send along with receipts.

```
Purpose | Role | Site Name
```

Example:

```
Cement | Contractor | Jubilee Hills Site
```

This provides **semantic context** for each transaction.

Now we know:

- **Where money is going**
- **Who received it**
- **Which project it belongs to**

---

## 3. How can I convert images into dashboards?

This was the hardest technical challenge.

### OCR Experiments

I tested multiple OCR engines.

| OCR Engine | Result |
|-------------|-------|
| Apple OCR | Rupee symbol inconsistent |
| Paddle OCR | Failed to detect currency |
| EasyOCR | Poor accuracy |
| Tesseract | Rupee symbol not detected |

### Main Problem

The **₹ (Rupee symbol)** was not being detected correctly, which broke amount extraction.

---

# Final Solution: Azure OCR Pipeline

Azure OCR successfully recognized:

- ₹ symbol
- Amount values
- Transaction metadata

And surprisingly:

> **It worked within the free tier without incurring any cost.**

---

# System Architecture

```
WhatsApp Group
      │
      ▼
iPhone WhatsApp Folder
      │
      ▼
Apple Shortcuts Automation
      │
      ▼
Image Sent to Raspberry Pi API
      │
      ▼
FastAPI Server (Ubuntu)
      │
      ▼
Azure OCR
      │
      ▼
JSON Post Processing
      │
      ▼
PostgreSQL Database
      │
      ▼
Power BI Dashboard
      │
      ▼
Daily Expense Insights on iPad
```

---

# Evolution of the Pipeline

This system went through **multiple iterations before reaching stability**.

---

## Pipeline V1

```
Photos → Apple OCR → FastAPI → PostgreSQL
```

Problems

- Apple OCR inconsistent
- Rupee symbol not detected
- Data unreliable

---

## Pipeline V2

```
Photos → Preprocess B/W → PaddleOCR → PostgreSQL
```

Problems

- Currency recognition still failed
- OCR accuracy too low

---

## Final Production Pipeline

```
Get Photos from WhatsApp Folder
        │
        ▼
Apple Shortcuts Loop
        │
        ▼
Send Image to FastAPI API
        │
        ▼
Azure OCR
        │
        ▼
Parse OCR JSON
        │
        ▼
Extract Amount / Receiver / Date
        │
        ▼
Save to PostgreSQL
        │
        ▼
Return Response to Shortcuts
        │
        ▼
Delete Image (avoid duplicate processing)
```

---

# Data Visualization

The processed transaction data is stored in **PostgreSQL**, which feeds into **Power BI dashboards**.

Metrics include:

- Expense by **project site**
- Expense by **purpose**
- Expense by **vendor**
- Daily / weekly / monthly spend
- Cash flow trends

The dashboard is installed on my user's **iPad**, which updates automatically.

---

# Cost

| Component | Cost |
|-----------|------|
| Raspberry Pi Server | One-time hardware |
| Azure OCR | Free tier |
| Apple Shortcuts | Free |
| PostgreSQL | Local |
| Power BI | Free |

**Total Operational Cost: 0**

---

# Security

The system is highly secure because:

- Data processing happens on **local Raspberry Pi**
- Database is **not exposed publicly**
- No third-party SaaS expense trackers
- Only **OCR API call leaves the local system**

---

# Key Features

- Fully automated expense ingestion
- OCR based financial data extraction
- Context aware transaction classification
- Real-time business dashboards
- Zero operational cost
- Privacy-preserving architecture

---

# The Most Underrated Tool: Apple Shortcuts

This project heavily relies on **Apple Shortcuts**, which acts as:

- A **mobile workflow orchestrator**
- A **trigger system**
- An **API client**
- A **loop processor**
- A **data pipeline bridge**

Despite being designed for automation on iPhones, it can function as a **lightweight ETL orchestration layer**.

This project demonstrates how **consumer automation tools can power real-world data pipelines.**

---

# Tech Stack

### Backend
- Python
- FastAPI
- PostgreSQL

### AI / OCR
- Azure OCR
- Paddle OCR (experimental)
- Tesseract (experimental)

### Automation
- Apple Shortcuts
- WhatsApp workflow

### Infrastructure
- Raspberry Pi
- Ubuntu Server

### Visualization
- Power BI

---

# Impact

This system now:

- Tracks **100% of business transactions**
- Eliminates **manual bookkeeping**
- Generates **daily financial insights**
- Helps make **data-driven business decisions**

And it runs **fully automatically.**

---

# Why This Project Matters

This project demonstrates:

- Real-world **AI system design**
- OCR pipeline experimentation
- Cost-optimized architecture
- Mobile automation integration
- Edge computing with Raspberry Pi
- End-to-end **data engineering pipeline**

---

#  Author

**Ashruth Kadira**

AI / ML Engineer  
Python • Data Engineering • OCR Systems • Automation • Backend Systems

---

# Deploy to Azure App Service

The repository includes a GitHub Actions workflow that deploys the `main` branch to an existing Azure App Service on every push. It also supports manual runs from the GitHub Actions tab.

## Create the Azure web app

Create an **App Service** using **Linux** and a supported Python runtime (Python 3.12 is a suitable choice). In the app's **Configuration → General settings**, set the startup command to:

```text
gunicorn --bind=0.0.0.0:8000 --workers=2 --worker-class=uvicorn.workers.UvicornWorker azure_app:app
```

In **Configuration → Application settings**, add these settings. The names must match exactly because the application reads them as environment variables:

| Setting | Value |
| --- | --- |
| `SCM_DO_BUILD_DURING_DEPLOYMENT` | `true` |
| `api_key` | A long, random API key for calling this API |
| `azure_endpoint` | Azure Vision endpoint URL |
| `azure_key` | Azure Vision key |
| `DATABASE_URL` | Supabase PostgreSQL connection string, including the database password |
| `TRANSACTIONS_TABLE` | Receipt insert table. The default is `transactions_live`. |
| `RECEIPT_BLOB_ACCOUNT` | Set to `mgstorageaccount` to enable production receipt archiving after applying the migration. Leave unset for OCR and transaction ingestion alone. |
| `RECEIPT_BLOB_CONTAINER` | Private receipt container. Defaults to `transactions`. Use separate storage in development. |

Use the App Service application settings for credentials; do not commit `.env` to GitHub. For Supabase, open your project, select **Connect**, choose **Session pooler**, copy its connection string, replace `[YOUR-DATABASE-PASSWORD]` with the URL-encoded database password, and store the result as `DATABASE_URL`. Session pooler is reachable from IPv4-only hosts such as many managed app environments. The application requires TLS and will connect with `sslmode=require`.

The existing `transactions_live` table must be created in the Supabase database before sending receipt uploads.

## Receipt image archiving

1. Apply `supabase/migrations/20261211193147_receipt_image_uploads.sql` to the target database before enabling archiving. The migration defaults to `public.transactions_live`. To rehearse against an isolated development database, select the test ledger in the same psql session.

   ```sql
   SET mg.receipt_ledger = 'public.transactions_dev';
   \i supabase/migrations/20261211193147_receipt_image_uploads.sql
   ```

2. Keep the `receipt_uploads` schema outside the Supabase Data API. For a dedicated API database role, grant `USAGE` on the schema and `SELECT, INSERT, UPDATE` on the corresponding queue table. The role also needs its existing ledger insert privileges and `SELECT (id)` for the generated ID.
3. Keep the container private. Grant the App Service managed identity **Storage Blob Data Contributor** on the container, set the Blob settings above, and restart the app. Use separate Blob storage and credentials for development.

The Shortcut sends its usual `x-api-key` header and a raw image body or multipart upload in the `image` or `file` field. With or without archiving, `POST /extract-receipt` responds with HTTP 200 and the legacy `message`, `data`, and `confidence` fields. When archiving is enabled, PostgreSQL commits the payment and a temporary copy of the original image before acknowledging the request. A background worker uploads after commit, retries after storage errors or restarts, and clears the temporary bytes after Azure confirms storage. Identical image bytes reuse the saved transaction. A different screenshot of the same payment is outside this duplicate check.

The blob key is `<ledger schema>/<ledger table>/<transaction id>/<image SHA-256>`. Keep the storage destination consistent while uploads are pending. This query shows the production queue status.

```sql
SELECT transaction_id, attempts, retry_at
FROM receipt_uploads."public.transactions_live"
WHERE uploaded_at IS NULL
ORDER BY retry_at;
```

To run the regression tests, install the runtime requirements plus `pytest` and `httpx`. Set `RECEIPT_TEST_ADMIN_DSN` to a loopback PostgreSQL login that can create disposable databases and run `python -m pytest`. Tests use synthetic receipts and mock Azure calls.

## Development environment

Use a separate development App Service and a development database with development-only credentials. In the development App Service, configure `DATABASE_URL` for the development database and set `TRANSACTIONS_TABLE=public.transactions_dev`. Create the development table with the receipt columns used by `transactions_live` before testing uploads.

The `dev` branch deploys through the `development` GitHub Actions environment. Configure that environment with `DEV_AZURE_WEBAPP_NAME` and `DEV_AZURE_WEBAPP_PUBLISH_PROFILE` for the development App Service.

For end-to-end local development, use the [local integration environment](dev/local/README.md). It applies the repository migrations to local PostgreSQL and runs Angular, FastAPI, Supabase Auth, Azurite and a synthetic OCR fixture. Clone the Angular source from [MG-OS-FRONTEND](https://github.com/AshruthKadira/MG-OS-FRONTEND) and pass its checkout path with `-Frontend` if it is outside the default sibling directory.

For receipt-only development, set `api_key`, `azure_endpoint`, `azure_key`, `DATABASE_URL`, and `TRANSACTIONS_TABLE=public.transactions_dev` in the Git-ignored `.env`. TLS is required by default. The local integration launcher sets `DATABASE_SSLMODE=disable` for its explicit loopback database. Restart the local API after changing its environment.

For separate frontend and backend origins, set `CORS_ALLOWED_ORIGINS` to a comma-separated list of exact frontend origins.

`GET /health` checks application liveness. `GET /ready` checks database connectivity and returns HTTP 503 if the database is unavailable.

The operations API uses `SUPABASE_URL` for user authentication. Set it to the isolated Supabase project URL and configure that project with ES256 or RS256 JWT signing keys. Apply the business membership migration to the test project. `GET /api/v1/me` accepts a Supabase access token and requires a provisioned profile and an active business membership.

Apply the directory migrations in order after membership in the isolated test database. Directory routes are under `/api/v1/businesses/{business_id}` for clients, client contacts, client aliases, projects, project milestones, project aliases, workforce, contractor engagements, vendors and vendor aliases. Use `GET` to list or read, `POST` to create, `PUT` to replace, and `DELETE` to delete. Lists accept `q`, `limit` and `offset`, plus `status`, `client_id`, `project_id` or `vendor_id` where supported. Referenced records return HTTP 409 when deletion would break a relationship. The same business has a read-only `audit-logs` endpoint.

## Business operations

Apply the migrations in order to an isolated database containing the receipt ledger. The operations API reads `public.transactions_live`. For integrated local or staging tests, use that table name in a separate database. The standalone receipt regression tests can still use `transactions_dev`.

| Setting | Purpose |
| --- | --- |
| `RECEIPT_BUSINESS_ID` | Business UUID assigned by the server to new Shortcut receipts for this deployment. Enable after applying the ledger migration and provisioning that business. Existing rows require separately verified ownership. |
| `LEDGER_QUESTIONS_ENABLED=true` | Start the worker that converts committed missing-context jobs into pending business questions. The API also accepts explicit questions from authenticated callers. |
| `BUSINESS_FILES_ENABLED=true` | Enable document and attachment uploads and delivery. Requires the business activity migration and a configured private receipt Blob container. |

In live Angular mode, **Workforce** includes profiles, assignments, agreements and attendance. **Cash flow** includes manual transactions, categories and attachments. **Needs context** allows partial ledger edits and validated answers. **Business activity** includes events, reminders, documents and audit history. The configured category direction and required links govern ledger completeness. Split allocations remain deferred.

The ledger migration enables RLS and revokes direct browser-role access to the ledger. The server database role must have the required table and queue privileges. Before any hosted rollout, verify existing callers and grants, restore a backup in staging, and test ingestion, background delivery and membership boundaries there.

## Connect the GitHub branch

In the GitHub repository, open **Settings → Secrets and variables → Actions**:

1. Add the repository variable `AZURE_WEBAPP_NAME` with the exact App Service name.
2. Add the repository secret `AZURE_WEBAPP_PUBLISH_PROFILE` with the publish profile XML downloaded from the App Service's **Get publish profile** option.
3. Push or merge a commit to `main`. The `Deploy FastAPI to Azure App Service` workflow will deploy it. You can also start it manually from **Actions**.

After deployment, the FastAPI docs are available at `/docs`. Receipt requests need the `x-api-key` header and the configured Azure Vision and PostgreSQL services.
