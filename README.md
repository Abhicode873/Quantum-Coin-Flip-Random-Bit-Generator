# Quantum Coin Flip — Live Full-Stack Web App

 open **https://quantum-coin-flip-random-bit-generator-abhicode.vercel.app** in your browser.

Full-stack **Flask + Qiskit** website for **Project 2: Quantum Coin Flip / Random Bit Generator**.

## Structure
- `app.py` — Flask backend with live Qiskit API endpoints (`/api/coin-flip`, `/api/qrng`, `/api/dice`, `/api/pick`)
- `templates/index.html` — Frontend dashboard using Tailwind CSS & Chart.js
- `requirements.txt` — Python dependencies

## Run in VS Code (inside your `.venv`)
```powershell
pip install -r requirements.txt
python app.py
```

Then open **http://127.0.0.1:5000** in your browser
