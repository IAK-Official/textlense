# Put TextLens online (AWS Lightsail, no Docker)

```
Visitor → Nginx (port 80/443) → /api → Python backend (port 8000)
                              → /    → Next.js website (port 3000)
```
Ports 8000 and 3000 can only be reached from inside the server.

## 1. Create the server
In https://lightsail.aws.amazon.com choose **Create instance**:
- Region: one close to your users, e.g. Mumbai
- Platform: **Linux/Unix**, then **OS Only**, then **Ubuntu 24.04 LTS**
- Plan: **$12 per month** (2 GB memory, 2 vCPUs, 60 GB disk)
- Name: `textlens`

Then, in the instance's **Networking** tab:
- Create and attach a **static IP**, so the address never changes. It is free while attached.
- Add a firewall rule: **HTTPS**, port 443. HTTP and SSH are already open.

To type commands on the server, open the instance and click **Connect using SSH**.

## 2. Download the code (on the server)
**Public repository:**
```bash
git clone https://github.com/IAK-Official/textlense.git textlens
```
**Private repository:** the server needs its own read-only key.
```bash
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519 -N ""
cat ~/.ssh/id_ed25519.pub
```
Copy the printed line to GitHub: the repository's **Settings > Deploy keys > Add deploy key**
(leave "Allow write access" off). Then:
```bash
git clone git@github.com:IAK-Official/textlense.git textlens
```

## 3. Install (on the server)
```bash
cd ~/textlens
cp .env.example .env
nano .env                  # paste the key after GEMINI_API_KEY= ; save: Ctrl+O, Enter ; close: Ctrl+X
bash deploy/setup.sh       # takes several minutes
```
Open `http://YOUR-STATIC-IP` when it says that TextLens is running.

## 4. HTTPS (needs a domain name)
Point the domain's **A record** to the static IP. When it works with `http://`, run on the server:
```bash
sudo sed -i 's/server_name _;/server_name YOUR-DOMAIN;/' /etc/nginx/sites-available/textlens
sudo apt-get install -y certbot python3-certbot-nginx
sudo certbot --nginx -d YOUR-DOMAIN
```
The free certificate renews itself.

## Update the app later
Push the changes to GitHub, then run on the server:
```bash
cd ~/textlens && git pull && bash deploy/setup.sh
```

## Useful commands (on the server)
| Command | What it does |
|---|---|
| `systemctl status textlens-backend textlens-frontend` | Is it running? |
| `sudo journalctl -u textlens-backend -n 50` | Last messages of the backend |
| `sudo systemctl restart textlens-backend` | Restart the backend |
| `free -h` | Memory use |

## Costs
Lightsail charges for a server until you **delete** it. Stopping it is not enough.
Delete the static IP too, because an unattached one costs money.
