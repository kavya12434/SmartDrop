from flask import Flask
import requests

app = Flask(__name__)

# ---- FIXED ----
CUSTOMER = "http://127.0.0.1:5001"

@app.route('/')
def ui():
    return '''
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>SmartLock - Delivery Portal</title>
  <meta name="description" content="Delivery Agent Portal for SmartLock smart locker system" />
  <script src="https://cdn.tailwindcss.com"></script>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    * { font-family: \'Inter\', sans-serif; box-sizing: border-box; }

    body {
      background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
      min-height: 100vh;
    }

    .glass-card {
      background: rgba(255, 255, 255, 0.05);
      backdrop-filter: blur(20px);
      -webkit-backdrop-filter: blur(20px);
      border: 1px solid rgba(255, 255, 255, 0.10);
      box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
    }

    .info-row {
      background: rgba(255, 255, 255, 0.04);
      border: 1px solid rgba(255, 255, 255, 0.08);
    }

    .btn-primary {
      background: linear-gradient(135deg, #6366f1, #8b5cf6);
      transition: all 0.2s ease;
      box-shadow: 0 4px 20px rgba(99, 102, 241, 0.35);
    }
    .btn-primary:hover:not(:disabled) {
      transform: translateY(-2px);
      box-shadow: 0 8px 30px rgba(99, 102, 241, 0.5);
    }
    .btn-primary:active:not(:disabled) {
      transform: translateY(0);
    }
    .btn-primary:disabled {
      opacity: 0.6;
      cursor: not-allowed;
    }

    .btn-success {
      background: linear-gradient(135deg, #10b981, #059669);
      box-shadow: 0 4px 20px rgba(16, 185, 129, 0.35);
    }

    .status-dot {
      width: 8px; height: 8px; border-radius: 50%;
      background: #6366f1;
      animation: pulse-dot 2s infinite;
    }
    @keyframes pulse-dot {
      0%, 100% { opacity: 1; transform: scale(1); }
      50% { opacity: 0.5; transform: scale(1.3); }
    }

    .logo-ring {
      background: linear-gradient(135deg, #6366f1, #8b5cf6);
      box-shadow: 0 0 0 4px rgba(99,102,241,0.2), 0 0 0 8px rgba(99,102,241,0.1);
    }

    .spinner {
      border: 2px solid rgba(255,255,255,0.3);
      border-top-color: #fff;
      border-radius: 50%;
      width: 18px; height: 18px;
      animation: spin 0.7s linear infinite;
      display: inline-block;
    }
    @keyframes spin { to { transform: rotate(360deg); } }

    .toast {
      position: fixed; bottom: 24px; left: 50%; transform: translateX(-50%) translateY(80px);
      background: rgba(30, 30, 50, 0.95);
      border: 1px solid rgba(255,255,255,0.12);
      backdrop-filter: blur(16px);
      border-radius: 16px;
      padding: 14px 24px;
      color: #fff;
      font-size: 14px;
      font-weight: 500;
      z-index: 1000;
      transition: transform 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
      white-space: nowrap;
      display: flex; align-items: center; gap: 10px;
    }
    .toast.show { transform: translateX(-50%) translateY(0); }
    .toast-icon { width: 20px; height: 20px; flex-shrink: 0; }
  </style>
</head>

<body class="flex items-center justify-center min-h-screen p-5">

  <!-- TOAST -->
  <div id="toast" class="toast">
    <svg class="toast-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" />
    </svg>
    <span id="toastMsg">Request Sent Successfully</span>
  </div>

  <!-- MAIN CARD -->
  <div class="glass-card rounded-3xl w-full max-w-sm p-8 flex flex-col gap-8">

    <!-- HEADER -->
    <div class="flex flex-col items-center gap-4">
      <div class="logo-ring rounded-2xl w-16 h-16 flex items-center justify-center">
        <svg width="32" height="32" fill="none" stroke="white" viewBox="0 0 24 24">
          <rect x="2" y="7" width="20" height="14" rx="2" stroke-width="1.8"/>
          <path d="M16 7V5a2 2 0 00-2-2h-4a2 2 0 00-2 2v2" stroke-width="1.8"/>
          <line x1="12" y1="12" x2="12" y2="16" stroke-width="2" stroke-linecap="round"/>
          <circle cx="12" cy="12" r="1" fill="white"/>
        </svg>
      </div>
      <div class="text-center">
        <p class="text-xs font-semibold uppercase tracking-widest text-indigo-400 mb-1">SmartLock</p>
        <h1 class="text-2xl font-bold text-white">Delivery Portal</h1>
        <p class="text-sm text-slate-400 mt-1">Scan &amp; request locker access</p>
      </div>
    </div>

    <!-- DIVIDER -->
    <div class="h-px bg-white" style="opacity:0.07"></div>

    <!-- RESIDENT INFO -->
    <div class="flex flex-col gap-3">
      <p class="text-xs font-semibold uppercase tracking-widest text-slate-500">Resident Details</p>

      <div class="info-row rounded-2xl px-4 py-3 flex items-center gap-3">
        <div class="w-8 h-8 rounded-xl bg-indigo-500 bg-opacity-20 flex items-center justify-center flex-shrink-0">
          <svg width="16" height="16" fill="none" stroke="#818cf8" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"/>
          </svg>
        </div>
        <div>
          <p class="text-xs text-slate-500 font-medium">Resident Name</p>
          <p class="text-sm font-semibold text-white">Resident 1</p>
        </div>
      </div>

      <div class="info-row rounded-2xl px-4 py-3 flex items-center gap-3">
        <div class="w-8 h-8 rounded-xl bg-violet-500 bg-opacity-20 flex items-center justify-center flex-shrink-0">
          <svg width="16" height="16" fill="none" stroke="#a78bfa" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6"/>
          </svg>
        </div>
        <div>
          <p class="text-xs text-slate-500 font-medium">Flat Number</p>
          <p class="text-sm font-semibold text-white">1101</p>
        </div>
      </div>

      <div class="info-row rounded-2xl px-4 py-3 flex items-center gap-3">
        <div class="w-8 h-8 rounded-xl bg-emerald-500 bg-opacity-20 flex items-center justify-center flex-shrink-0">
          <svg width="16" height="16" fill="none" stroke="#34d399" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 5a2 2 0 012-2h3.28a1 1 0 01.948.684l1.498 4.493a1 1 0 01-.502 1.21l-2.257 1.13a11.042 11.042 0 005.516 5.516l1.13-2.257a1 1 0 011.21-.502l4.493 1.498a1 1 0 01.684.949V19a2 2 0 01-2 2h-1C9.716 21 3 14.284 3 6V5z"/>
          </svg>
        </div>
        <div>
          <p class="text-xs text-slate-500 font-medium">Contact</p>
          <p class="text-sm font-semibold text-white">+91 987*******</p>
        </div>
      </div>
    </div>

    <!-- DIVIDER -->
    <div class="h-px bg-white" style="opacity:0.07"></div>

    <!-- ACTION -->
    <div class="flex flex-col gap-3">
      <button
        id="requestBtn"
        onclick="sendRequest()"
        class="btn-primary w-full py-4 rounded-2xl text-white font-semibold text-base flex items-center justify-center gap-2"
      >
        <svg id="btnIcon" width="20" height="20" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 11V7a4 4 0 018 0m-4 8v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2z"/>
        </svg>
        <span id="btnText">Request Locker Access</span>
      </button>

      <!-- Confirmation message (hidden by default) -->
      <div id="confirmBanner" class="hidden rounded-2xl px-4 py-3 flex items-center gap-3" style="background: rgba(16,185,129,0.1); border: 1px solid rgba(16,185,129,0.25);">
        <svg width="18" height="18" fill="none" stroke="#10b981" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/>
        </svg>
        <p class="text-sm font-medium text-emerald-400">Request Sent Successfully</p>
      </div>
    </div>

    <!-- FOOTER -->
    <div class="flex items-center justify-center gap-2 -mb-2">
      <div class="status-dot"></div>
      <p class="text-xs text-slate-600 font-medium">Secure connection active</p>
    </div>

  </div>

<script>
  let requested = false;

  async function sendRequest() {
    if (requested) return;

    const btn = document.getElementById(\'requestBtn\');
    const icon = document.getElementById(\'btnIcon\');
    const text = document.getElementById(\'btnText\');
    const banner = document.getElementById(\'confirmBanner\');

    // Loading state
    btn.disabled = true;
    icon.outerHTML = \'<span class="spinner" id="btnIcon"></span>\';
    text.textContent = \'Sending Request...\';

    try {
      await fetch(\'/request\', { method: \'POST\' });
      requested = true;

      // Success state
      document.getElementById(\'btnIcon\').outerHTML = \'<svg id="btnIcon" width="20" height="20" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/></svg>\';
      text.textContent = \'Request Sent\';
      btn.classList.remove(\'btn-primary\');
      btn.classList.add(\'btn-success\');

      // Show confirmation banner
      banner.classList.remove(\'hidden\');
      banner.classList.add(\'flex\');

      // Show toast
      showToast(\'Request sent to resident successfully\');

      // Re-enable after 10 seconds
      setTimeout(() => {
        requested = false;
        btn.disabled = false;
        btn.classList.add(\'btn-primary\');
        btn.classList.remove(\'btn-success\');
        document.getElementById(\'btnIcon\').outerHTML = \'<svg id="btnIcon" width="20" height="20" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 11V7a4 4 0 018 0m-4 8v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2z"/></svg>\';
        text.textContent = \'Request Locker Access\';
        banner.classList.add(\'hidden\');
        banner.classList.remove(\'flex\');
      }, 10000);

    } catch (e) {
      btn.disabled = false;
      document.getElementById(\'btnIcon\').outerHTML = \'<svg id="btnIcon" width="20" height="20" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 11V7a4 4 0 018 0m-4 8v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2z"/></svg>\';
      text.textContent = \'Request Locker Access\';
      showToast(\'Connection error. Please try again.\');
    }
  }

  function showToast(msg) {
    const toast = document.getElementById(\'toast\');
    document.getElementById(\'toastMsg\').textContent = msg;
    toast.classList.add(\'show\');
    setTimeout(() => toast.classList.remove(\'show\'), 3500);
  }
</script>

</body>
</html>
'''

@app.route('/request', methods=['POST'])
def req():
    print("Sending request to customer...")
    requests.post(CUSTOMER + "/new-request")
    return "OK"

app.run(host='0.0.0.0', port=5000)