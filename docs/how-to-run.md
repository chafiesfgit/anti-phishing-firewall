# How to run (Windows, PowerShell)

Requirements: Git and Python 3.13 (the saved models need scikit-learn 1.6.1, which has no wheels for newer Python versions).

## 0. First-time setup (once)

```powershell
git clone https://github.com/chafiesfgit/anti-phishing-firewall.git phishing-firewall
cd phishing-firewall
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Invoke-WebRequest https://github.com/chafiesfgit/anti-phishing-firewall/releases/download/v1.0/model.safetensors -OutFile models\distilbert_body\model.safetensors
```

The last command downloads the DistilBERT weights (~255 MB), which are not stored in the repository (see [`../models/README.md`](../models/README.md)).

## 1. Open a terminal in the project folder

In VS Code: **File → Open Folder…** and choose `phishing-firewall`, then **Terminal → New Terminal**.

Or in any PowerShell window, go to the project folder:

```powershell
cd path\to\phishing-firewall
```

The prompt must end with `phishing-firewall>` before you run the next commands.

## 2. Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

`(.venv)` now appears at the start of the prompt.

## 3. Run the parity test

Checks that the local engine reproduces the Kaggle scores on the 40 demo emails (expected: `Matching actions: 40 / 40`).

```powershell
python tests\check_parity.py
```

## 4. Start the web app

```powershell
python app.py
```

Wait for the line `Firewall ready. Open  http://127.0.0.1:5000  in your browser.` (the models take a few seconds to load).

## 5. Open the app in the browser

Open **http://127.0.0.1:5000**, or from a second PowerShell window:

```powershell
Start-Process "http://127.0.0.1:5000"
```

| Page | URL |
|---|---|
| Analyze an email | http://127.0.0.1:5000/ |
| Live inbox simulation | http://127.0.0.1:5000/inbox |
| Model performance | http://127.0.0.1:5000/performance |

## 6. Stop the app

Click in the terminal where the app is running and press **Ctrl+C**.

## If PowerShell blocks the activation script

If step 2 fails with *"running scripts is disabled on this system"*, allow local scripts for your user account (one time only), then activate again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
.\.venv\Scripts\Activate.ps1
```

Alternative without changing any setting: skip activation and call the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe tests\check_parity.py
.\.venv\Scripts\python.exe app.py
```
