"""Local stack only. Run through stack.ps1 from the backend checkout."""

import argparse
from contextlib import closing
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import sys
from threading import Thread
from time import monotonic, sleep
from urllib.parse import urlsplit
from uuid import uuid4

from azure.core.exceptions import ResourceExistsError
from azure.storage.blob import ContainerClient
from dotenv import dotenv_values, load_dotenv
import psycopg2
import requests
import uvicorn


ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / ".local-dev/stack"
APP_URL = "http://127.0.0.1:8010"
OCR_URL = "http://127.0.0.1:8011"
BUSINESS = "50000000-0000-4000-8000-000000000001"
EMAIL = "owner@mahendra.test"
CONTAINER = "transactions"


def password():
    path = STATE / "owner-password.txt"
    if not path.exists():
        path.write_text(secrets.token_urlsafe(24), encoding="utf-8")
    return path.read_text(encoding="utf-8").strip()


def check_local(url, port, scheme):
    target = urlsplit(url)
    if target.hostname not in {"127.0.0.1", "localhost"} or target.port != port or target.scheme != scheme:
        raise SystemExit(f"Expected a local {scheme} endpoint on port {port}")


def blob_container():
    return ContainerClient.from_connection_string(
        "UseDevelopmentStorage=true", CONTAINER, api_version="2023-11-03", retry_total=0
    )


def prepare(status):
    api_url = status["API_URL"]
    database_url = status["DB_URL"]
    check_local(api_url, 55321, "http")
    check_local(database_url, 55322, "postgresql")
    public_key = status.get("PUBLISHABLE_KEY") or status["ANON_KEY"]
    secret = status.get("SERVICE_ROLE_KEY") or status["SECRET_KEY"]
    admin_url = api_url + "/auth/v1/admin/users"
    headers = {"apikey": secret, "Authorization": f"Bearer {secret}"}
    response = requests.get(admin_url, headers=headers, timeout=10)
    response.raise_for_status()
    owner = next((entry for entry in response.json()["users"] if entry["email"] == EMAIL), None)
    if owner is None:
        response = requests.post(admin_url, headers=headers, timeout=10, json={
            "email": EMAIL, "password": password(), "email_confirm": True,
        })
        response.raise_for_status()
        owner = response.json()
    with closing(psycopg2.connect(database_url, connect_timeout=5)) as conn, conn, conn.cursor() as cursor:
        cursor.execute("INSERT INTO public.businesses (id, name) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                       (BUSINESS, "Mahendra Local Demo"))
        cursor.execute("INSERT INTO public.user_profiles (id, full_name) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                       (owner["id"], "Local owner"))
        cursor.execute("""INSERT INTO public.business_members (business_id, user_id, role)
            VALUES (%s, %s, 'owner') ON CONFLICT (business_id,user_id) DO NOTHING""", (BUSINESS, owner["id"]))
    try:
        blob_container().create_container()
    except ResourceExistsError:
        pass
    env_file = STATE / "backend.env"
    env_file.write_text("\n".join([
        f"DATABASE_URL={database_url}", "DATABASE_SSLMODE=disable",
        f"SUPABASE_URL={api_url}", "TRANSACTIONS_TABLE=public.transactions_live",
        f"RECEIPT_BUSINESS_ID={BUSINESS}", "RECEIPT_BLOB_ACCOUNT=devstoreaccount1",
        f"RECEIPT_BLOB_CONTAINER={CONTAINER}", "LEDGER_QUESTIONS_ENABLED=true", "BUSINESS_FILES_ENABLED=true",
        f"azure_endpoint={OCR_URL}", "azure_key=local-fixture",
        f"api_key={dotenv_values(env_file).get('api_key') or secrets.token_urlsafe(24)}",
        f"CORS_ALLOWED_ORIGINS={APP_URL}",
    ]) + "\n", encoding="utf-8")
    (STATE / "browser.json").write_text(json.dumps({
        "preview": False, "apiBase": "", "supabaseUrl": api_url, "supabasePublishableKey": public_key,
    }), encoding="utf-8")
    print(f"Local owner: {EMAIL}\nPassword file: {STATE / 'owner-password.txt'}")


class OCRFixture(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/vision/v3.2/read/analyze":
            self.send_error(404)
            return
        self.rfile.read(int(self.headers["Content-Length"]))
        self.send_response(202)
        self.send_header("Operation-Location", OCR_URL + "/result")
        self.end_headers()

    def do_GET(self):
        if self.path != "/result":
            self.send_error(404)
            return
        lines = [
            "\u092a\u0947", "Transaction Successful", "09:30 AM on 13 Dec 2026",
            "Paid to", "Local Paint Store", "\u20b9 125", "Message", "Paint for local demo",
            "Transaction ID", "T2612130930000000001", "UTR: 123456789012",
        ]
        response = json.dumps({"status": "succeeded", "analyzeResult": {"readResults": [{
            "lines": [{"text": line, "boundingBox": [0, 0, 1, 0, 1, 1, 0, 1]} for line in lines],
        }]}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)


def serve(frontend):
    browser = frontend / "dist/mahendra/browser"
    if not (browser / "index.html").is_file():
        raise SystemExit(f"Build Angular before serving it from {browser}")
    config = STATE / "backend.env"
    values = dotenv_values(config)
    check_local(values["DATABASE_URL"], 55322, "postgresql")
    check_local(values["SUPABASE_URL"], 55321, "http")
    if values["azure_endpoint"] != OCR_URL:
        raise SystemExit("Expected the local OCR fixture")
    load_dotenv(config, override=True)

    sys.path.insert(0, str(ROOT))
    from azure_app import app
    from fastapi.responses import FileResponse
    from mg_receipt_api.app.modules.files import router as files
    from mg_receipt_api.services import receipt_images
    from starlette.exceptions import HTTPException
    from starlette.staticfiles import StaticFiles

    receipt_images.blob_container = blob_container
    files.blob_container = blob_container

    @app.get("/config.json", include_in_schema=False)
    def browser_config():
        return FileResponse(STATE / "browser.json", headers={"Cache-Control": "no-store"})

    class AngularFiles(StaticFiles):
        async def get_response(self, path, scope):
            try:
                return await super().get_response(path, scope)
            except HTTPException as exc:
                if exc.status_code != 404 or "." in Path(path).name or path.startswith("api/"):
                    raise
                return await super().get_response("index.html", scope)

    app.mount("/", AngularFiles(directory=browser, html=True))
    with ThreadingHTTPServer(("127.0.0.1", 8011), OCRFixture) as ocr:
        thread = Thread(target=ocr.serve_forever, daemon=True)
        thread.start()
        try:
            uvicorn.run(app, host="127.0.0.1", port=8010)
        finally:
            ocr.shutdown()
            thread.join()


def smoke():
    env = dotenv_values(STATE / "backend.env")
    browser = json.loads((STATE / "browser.json").read_text())
    response = requests.post(browser["supabaseUrl"] + "/auth/v1/token?grant_type=password",
                             headers={"apikey": browser["supabasePublishableKey"]},
                             json={"email": EMAIL, "password": password()}, timeout=10)
    response.raise_for_status()
    with requests.Session() as client:
        client.headers["Authorization"] = "Bearer " + response.json()["access_token"]
        ready = client.get(APP_URL + "/ready", timeout=10)
        ready.raise_for_status()
        me = client.get(APP_URL + "/api/v1/me", timeout=10)
        me.raise_for_status()
        if me.json()["memberships"][0]["id"] != BUSINESS:
            raise SystemExit("Wrong local membership")
        payload = b"Local OCR fixture " + uuid4().bytes
        digest = sha256(payload).hexdigest()
        upload = client.post(APP_URL + "/extract-receipt", data=payload,
                             headers={"x-api-key": env["api_key"]}, timeout=10)
        upload.raise_for_status()
        receipt = upload.json()
        if set(receipt) != {"message", "data", "confidence"}:
            raise SystemExit("The receipt endpoint changed its response fields")
        if receipt["data"]["amount"] != 125:
            raise SystemExit("The receipt parser did not return the fixture amount")
        base = APP_URL + f"/api/v1/businesses/{BUSINESS}"
        deadline = monotonic() + 25
        while monotonic() < deadline:
            attachments = client.get(base + "/files/transaction_attachments", timeout=10)
            attachments.raise_for_status()
            item = next((row for row in attachments.json() if row["object_key"].endswith("/" + digest)), None)
            if item:
                data = client.get(base + "/files/transaction_attachments/" + item["id"], timeout=10)
                data.raise_for_status()
                blob = blob_container().get_blob_client(item["object_key"])
                if data.content == blob.download_blob().readall() == payload:
                    print(f"Verified local sign-in, membership, OCR, ledger #{item['transaction_id']}, and blob delivery")
                    return
            sleep(1)
        raise SystemExit("The receipt attachment did not arrive in Azurite")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "serve", "smoke"))
    parser.add_argument("--frontend", type=Path)
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(json.load(sys.stdin))
    elif args.action == "serve":
        serve(args.frontend.resolve())
    else:
        smoke()


if __name__ == "__main__":
    main()
