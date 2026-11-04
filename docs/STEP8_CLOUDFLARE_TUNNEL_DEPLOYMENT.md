# AgentCloud Deployment: Step 8 — Cloudflare Tunnel Ingress

> **Project:** AgentCloud  
> **Server:** `krs-server-1` (Ubuntu 24.04 LTS)  
> **Target Ports:**
> - Frontend (Streamlit / Next.js): `http://127.0.0.1:8501` (or `3000`)
> - Backend API: `http://127.0.0.1:8000`
> - Traefik Gateway: `http://127.0.0.1:8080`
>
> **Status:** In Progress (Tracking & Execution)

---

## Progress Overview

| Phase | Description | Status | Notes |
| :--- | :--- | :---: | :--- |
| **8.1** | Local Origin Verification | ✅ Complete | Backend (`:8000`) and Frontend (`:8501`) return HTTP 200 locally |
| **8.2** | Host `cloudflared` Inspection | ✅ Complete | Inspected and identified missing standalone binary |
| **8.3** | `cloudflared` Installation & Setup | ✅ Complete | Installed `cloudflared` v2026.10.7 in `~/.local/bin/cloudflared` (available in `$PATH`) |
| **8.4** | Tunnel Token / Service Setup | ⚠️ Action Required | Configure connector token for tunnel `krs-server` (`6b87e346-6769-4d39-ba8b-f1247d2e829a`) |
| **8.5** | Cloudflare Zero Trust Routing | ⏳ Pending 8.4 | Add Public Hostname in Zero Trust Dashboard |
| **8.6** | Live Verification & TLS Ingress | ⏳ Pending 8.5 | Verify DNS, SSL/TLS handshake, API endpoints & CORS |

---

## Detailed Step-by-Step Instructions

### Step 8.1: Verify Local Origin Reachability
Before routing any public traffic through Cloudflare, the local origins must be verified to respond cleanly over loopback.

* [x] **Backend API:**
  ```bash
  curl -i http://127.0.0.1:8000/healthz
  ```
  *Result:* `HTTP/1.1 200 OK` — `{"status":"ok"}`
* [x] **Frontend Web App:**
  ```bash
  curl -i http://127.0.0.1:8501/
  ```
  *Result:* `HTTP/1.1 200 OK`

---

### Step 8.2 & 8.3: Install and Prepare `cloudflared` on Host

> [!IMPORTANT]
> A system check on `krs-server-1` confirmed `cloudflared: command not found`. To attach this host to the KRS Cloudflare Tunnel, `cloudflared` must first be installed.

#### Installation Commands:
```bash
# 1. Download official Cloudflare GPG key
sudo mkdir -p --mode=0755 /etc/apt/keyrings
curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg | sudo tee /etc/apt/keyrings/cloudflare-main.gpg >/dev/null

# 2. Add Cloudflare repository
echo "deb [signed-by=/etc/apt/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/cloudflared.list

# 3. Update & Install
sudo apt-get update
sudo apt-get install -y cloudflared

# 4. Verify version
cloudflared --version
```

---

### Step 8.4: Connect Host to Tunnel `krs-server`

According to the KRS infrastructure spec:
* **Tunnel Name:** `krs-server`
* **Tunnel ID:** `6b87e346-6769-4d39-ba8b-f1247d2e829a`
* **Service Credential File:** `/etc/cloudflared/token`

#### Service Setup:
1. Obtain the connector token for the existing `krs-server` tunnel from the Cloudflare Zero Trust Dashboard (or administrator).
2. Store the token securely in `/etc/cloudflared/token`:
   ```bash
   sudo mkdir -p /etc/cloudflared
   echo "YOUR_TUNNEL_TOKEN" | sudo tee /etc/cloudflared/token > /dev/null
   sudo chmod 600 /etc/cloudflared/token
   ```
3. Install and start the systemd service:
   ```bash
   sudo cloudflared service install $(cat /etc/cloudflared/token)
   # Or create systemd service referencing --token-file /etc/cloudflared/token
   sudo systemctl daemon-reload
   sudo systemctl enable --now cloudflared
   ```
4. Verify tunnel registration:
   ```bash
   sudo journalctl -u cloudflared -n 50 --no-pager | grep -E 'Starting tunnel|Registered tunnel connection'
   ```
   *Rule:* Check that the registered tunnel ID matches `6b87e346-6769-4d39-ba8b-f1247d2e829a`.

---

### Step 8.5: Configure Public Hostnames in Cloudflare Zero Trust

In the Cloudflare Zero Trust Dashboard:
1. Navigate to: **Networks** $\rightarrow$ **Connectors** $\rightarrow$ **Cloudflare Tunnels**.
2. Select tunnel `krs-server`.
3. Open **Public Hostnames** tab $\rightarrow$ Click **Add a public hostname**.
4. Configure routes:

| Hostname (Example) | Service Type | URL / Local Origin | Purpose |
| :--- | :---: | :--- | :--- |
| `agentcloud.kiitroboticsociety.in` | `HTTP` | `localhost:8501` | AgentCloud UI |
| `api.agentcloud.kiitroboticsociety.in` | `HTTP` | `localhost:8000` | AgentCloud Backend API |

> [!NOTE]
> Because `cloudflared` runs as a host service, `localhost:<PORT>` resolves directly to the host-mapped ports `8501` and `8000`.

---

### Step 8.6: Live Verification & Testing

Once routes are registered in Cloudflare:

1. **Verify Web UI:**
   ```bash
   curl -i https://agentcloud.kiitroboticsociety.in/
   ```
2. **Verify API Health:**
   ```bash
   curl -i https://api.agentcloud.kiitroboticsociety.in/healthz
   ```
3. **Verify API CORS Preflight:**
   ```bash
   curl -i -X OPTIONS https://api.agentcloud.kiitroboticsociety.in/api/v1/auth/login \
     -H "Origin: https://agentcloud.kiitroboticsociety.in" \
     -H "Access-Control-Request-Method: POST" \
     -H "Access-Control-Request-Headers: content-type,authorization"
   ```

---

## Operational Guardrails & Rules
- ❌ **Never** commit or paste `/etc/cloudflared/token` or tunnel tokens in chat, Git, or logs.
- ❌ **Never** overwrite `/etc/cloudflared/token` with a token from a different tunnel.
- ❌ **Never** use `docker compose down -v` on KRS-Server (preserves database volumes).
- ✅ Verify tunnel connector ID against the Cloudflare dashboard before routing live domains.

