# SQLGuard — Local DVWA SQL Injection Lab

SQLGuard is a beginner-friendly Flask + HTML/CSS/JavaScript dashboard for guided SQLMap checks against one fixed local target: DVWA at `http://127.0.0.1:8080`.

## Safety scope
- Flask binds to `127.0.0.1` only.
- The target URL and tested parameter are hard-coded in `app.py`.
- No arbitrary target input is accepted.
- SQLMap is launched with an argument list, not through a shell.
- Only three allow-listed actions are exposed: database-name detection, DVWA table listing, and users-table column inspection.
- No table dumping, password cracking, OS takeover, file-system access, or arbitrary SQLMap flags are exposed.
- Use only your own local lab or systems for which you have explicit written authorization.

## Requirements
Kali Linux / Debian-based Linux, Python 3, Docker, and SQLMap.

```bash
sudo apt update
sudo apt install docker.io sqlmap python3-venv -y
sudo systemctl enable --now docker
```

## 1. Start DVWA
SQLGuard expects the Docker container to be named `dvwa` and exposed on host port `8080`.

```bash
sudo docker run -d --name dvwa -p 8080:80 vulnerables/web-dvwa
sudo docker ps
```

Open `http://127.0.0.1:8080`. Sign in with the default DVWA lab credentials (`admin` / `password`), open Setup, select **Create / Reset Database**, then open **DVWA Security**, select **Low**, and submit. Open the SQL Injection module.

If the container name is already in use, inspect it first with `sudo docker ps -a`. Remove only an old DVWA lab container if you no longer need it. If port 8080 is occupied, stop the conflicting service or consistently update `DVWA_BASE` in `app.py` and the displayed setup instructions. Do not point the app at a public host.

## 2. Start SQLGuard
From the extracted project directory:

```bash
chmod +x run.sh
./run.sh
```

Then open `http://127.0.0.1:5000`.

Alternatively:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

## 3. Use the dashboard
1. Confirm Docker, SQLMap, and DVWA show as available.
2. In Firefox, while logged into DVWA, press **F12**.
3. Open **Storage → Cookies → http://127.0.0.1:8080**.
4. Copy only the `PHPSESSID` value. Do not share it.
5. Paste the value into SQLGuard.
6. Run the guided checks in order: **Detect SQLi + list databases**, **List DVWA tables**, then **Inspect users columns**.
7. Read or copy the output. History is held in memory for the current SQLGuard process and clears when the app restarts.

## 4. Stop the lab
Stop SQLGuard with `Ctrl+C`. Stop and remove DVWA when finished:

```bash
sudo docker stop dvwa
sudo docker rm dvwa
```

## Troubleshooting
- **SQLMap missing:** `sudo apt install sqlmap -y`
- **Docker missing / inactive:** `sudo apt install docker.io -y && sudo systemctl enable --now docker`
- **DVWA not loading:** `sudo docker ps` and `sudo docker logs dvwa`
- **Port busy:** `sudo ss -ltnp | grep ':8080'`
- **SQLMap reports no injection:** confirm DVWA is logged in, Low security is selected, the SQL Injection module is open, and the PHPSESSID is current.
- **Session rejected:** copy only the cookie value, without `PHPSESSID=` or spaces.

## Project structure
```text
SQLGuard/
├── app.py
├── requirements.txt
├── run.sh
├── README.md
├── templates/
│   └── index.html
└── static/
    ├── app.js
    └── style.css
```

## Notes
This is an educational local-lab application, not a production security scanner. Do not expose Flask to a LAN or the internet. The dashboard does not persist scan output to disk.
