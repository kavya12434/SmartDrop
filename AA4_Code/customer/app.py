from flask import Flask
from flask_socketio import SocketIO
import serial
import time
import threading

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# ---- SERIAL ----
try:
    ser = serial.Serial('COM3', 9600, timeout=1)
    time.sleep(2)
    print("Arduino Connected")
except:
    ser = None
    print("Arduino NOT Connected")

# ---- STATE ----
state = {
    "request": False,
    "package": "UNKNOWN",
    "last": "Never"
}

# ---- UNLOCK MODE ----
# Tracks why the locker is open: None | "delivery" | "self"
unlock_mode = None
# Active lock timer (so we can cancel if needed)
_lock_timer = None

# ---- SEND UPDATE ----
def send_update():
    socketio.emit("update", state)
    print("EMIT:", state)

# ---- LOCK SOLENOID ----
def lock_solenoid(reason="auto"):
    global unlock_mode, _lock_timer
    print(f"Locking solenoid ({reason})")
    send_command('L')          # 'L' = lock command to Arduino
    unlock_mode = None
    _lock_timer = None
    state["last"] = time.strftime("%H:%M:%S")
    send_update()

def cancel_lock_timer():
    global _lock_timer
    if _lock_timer and _lock_timer.is_alive():
        _lock_timer.cancel()
    _lock_timer = None

# ---- SERIAL LOOP ----
def serial_loop():
    global unlock_mode, _lock_timer
    while True:
        if ser and ser.in_waiting:
            try:
                line = ser.readline().decode().strip()
                print("Arduino:", line)

                if "STATUS:PRESENT" in line:
                    prev = state["package"]
                    state["package"] = "PRESENT"

                    # Delivery mode: package just arrived → start 5s lock countdown
                    if unlock_mode == "delivery" and prev != "PRESENT":
                        cancel_lock_timer()   # cancel any previous timer
                        print("Package detected! Locking in 5 seconds...")
                        _lock_timer = threading.Timer(
                            5.0, lock_solenoid, args=["package detected, 5s elapsed"]
                        )
                        _lock_timer.daemon = True
                        _lock_timer.start()

                elif "STATUS:EMPTY" in line:
                    state["package"] = "EMPTY"

                send_update()
            except:
                pass

        time.sleep(0.05)

threading.Thread(target=serial_loop, daemon=True).start()

# ---- RELIABLE SERIAL SEND ----
def send_command(cmd):
    if ser:
        try:
            print(f"Sending: {cmd}")
            time.sleep(0.1)
            for _ in range(3):
                ser.write((cmd + '\n').encode())   # MUST include \n for Arduino
                ser.flush()
                time.sleep(0.05)
            print("Command sent successfully")
        except Exception as e:
            print("SERIAL ERROR:", e)

# ---- SOCKET CONNECT ----
@socketio.on('connect')
def on_connect():
    print("Client connected")
    send_update()

# ---- UI ----
@app.route('/')
def ui():
    return '''
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>SmartLock - Resident Dashboard</title>
  <meta name="description" content="Resident control dashboard for SmartLock smart locker system" />
  <script src="https://cdn.tailwindcss.com"></script>
  <script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet" />
  <style>
    * { font-family: \'Inter\', sans-serif; box-sizing: border-box; }

    body {
      background: #080c18;
      background-image:
        radial-gradient(ellipse at 20% 10%, rgba(99,102,241,0.12) 0%, transparent 50%),
        radial-gradient(ellipse at 80% 80%, rgba(139,92,246,0.10) 0%, transparent 50%);
    }

    .glass {
      background: rgba(255,255,255,0.035);
      backdrop-filter: blur(16px);
      -webkit-backdrop-filter: blur(16px);
      border: 1px solid rgba(255,255,255,0.07);
    }

    .card-hover { transition: transform 0.2s ease, box-shadow 0.2s ease; }
    .card-hover:hover { transform: translateY(-2px); box-shadow: 0 12px 40px rgba(0,0,0,0.4); }

    .badge-green  { background: rgba(16,185,129,0.12); border: 1px solid rgba(16,185,129,0.3); color: #34d399; }
    .badge-yellow { background: rgba(251,191,36,0.12); border: 1px solid rgba(251,191,36,0.3); color: #fbbf24; }
    .badge-red    { background: rgba(239,68,68,0.12);  border: 1px solid rgba(239,68,68,0.3);  color: #f87171; }
    .badge-gray   { background: rgba(148,163,184,0.10); border: 1px solid rgba(148,163,184,0.2); color: #94a3b8; }

    .pulse-green  { background: #10b981; }
    .pulse-yellow { background: #fbbf24; }
    .pulse-red    { background: #ef4444; }
    .pulse-gray   { background: #64748b; }

    .live-dot {
      width: 8px; height: 8px; border-radius: 50%;
      animation: live-pulse 2s ease-in-out infinite;
    }
    @keyframes live-pulse {
      0%, 100% { opacity: 1; transform: scale(1); }
      50% { opacity: 0.4; transform: scale(1.4); }
    }

    .btn-approve {
      background: linear-gradient(135deg, #10b981, #059669);
      box-shadow: 0 4px 18px rgba(16,185,129,0.3);
      transition: all 0.2s ease;
    }
    .btn-approve:hover:not(:disabled) { transform: translateY(-2px); box-shadow: 0 8px 28px rgba(16,185,129,0.45); }
    .btn-approve:active:not(:disabled) { transform: translateY(0); }
    .btn-approve:disabled { opacity: 0.5; cursor: not-allowed; }

    .btn-self {
      background: linear-gradient(135deg, #f59e0b, #d97706);
      box-shadow: 0 4px 18px rgba(245,158,11,0.25);
      transition: all 0.2s ease;
    }
    .btn-self:hover:not(:disabled) { transform: translateY(-2px); box-shadow: 0 8px 28px rgba(245,158,11,0.4); }
    .btn-self:active:not(:disabled) { transform: translateY(0); }
    .btn-self:disabled { opacity: 0.5; cursor: not-allowed; }

    .modal-backdrop {
      position: fixed; inset: 0;
      background: rgba(0,0,0,0.75);
      backdrop-filter: blur(6px);
      display: flex; align-items: center; justify-content: center;
      z-index: 100;
      opacity: 0; pointer-events: none;
      transition: opacity 0.25s ease;
    }
    .modal-backdrop.visible { opacity: 1; pointer-events: all; }
    .modal-box {
      background: #0f1629;
      border: 1px solid rgba(99,102,241,0.25);
      box-shadow: 0 30px 80px rgba(0,0,0,0.7);
      transform: scale(0.92) translateY(16px);
      transition: transform 0.3s cubic-bezier(0.34,1.56,0.64,1);
    }
    .modal-backdrop.visible .modal-box { transform: scale(1) translateY(0); }

    .toast {
      position: fixed; bottom: 24px; right: 24px;
      background: rgba(15,22,41,0.95);
      border: 1px solid rgba(255,255,255,0.10);
      backdrop-filter: blur(16px);
      border-radius: 14px;
      padding: 14px 18px;
      color: #fff;
      font-size: 13px;
      font-weight: 500;
      z-index: 200;
      min-width: 240px;
      transform: translateX(110%);
      transition: transform 0.4s cubic-bezier(0.34,1.56,0.64,1);
      display: flex; align-items: center; gap: 10px;
    }
    .toast.show { transform: translateX(0); }
    @media (max-width: 480px) {
      .toast { right: 12px; left: 12px; min-width: unset; }
    }

    #logContainer {
      max-height: 280px;
      overflow-y: auto;
      scrollbar-width: thin;
      scrollbar-color: rgba(99,102,241,0.3) transparent;
    }
    #logContainer::-webkit-scrollbar { width: 4px; }
    #logContainer::-webkit-scrollbar-thumb { background: rgba(99,102,241,0.3); border-radius: 4px; }

    .log-entry {
      display: flex; gap: 12px;
      padding: 10px 0;
      border-bottom: 1px solid rgba(255,255,255,0.04);
      animation: fade-in 0.35s ease;
    }
    .log-entry:last-child { border-bottom: none; }
    @keyframes fade-in { from { opacity: 0; transform: translateY(-6px); } to { opacity: 1; transform: none; } }

    .log-line { width: 2px; border-radius: 2px; flex-shrink: 0; margin: 4px 0; }

    .spinner {
      border: 2px solid rgba(255,255,255,0.25);
      border-top-color: #fff;
      border-radius: 50%;
      width: 16px; height: 16px;
      animation: spin 0.6s linear infinite;
      display: inline-block; flex-shrink: 0;
    }
    @keyframes spin { to { transform: rotate(360deg); } }
  </style>
</head>

<body class="text-white min-h-screen">

<!-- MODAL POPUP -->
<div id="popup" class="modal-backdrop">
  <div class="modal-box rounded-3xl w-full max-w-sm mx-4 p-8">
    <div class="flex flex-col items-center gap-5 text-center">
      <div class="w-16 h-16 rounded-2xl flex items-center justify-center" style="background:rgba(99,102,241,0.15);border:1px solid rgba(99,102,241,0.3);">
        <svg width="32" height="32" fill="none" stroke="#818cf8" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4"/>
        </svg>
      </div>
      <div>
        <p class="text-xs font-semibold uppercase tracking-widest text-indigo-400 mb-1">Incoming</p>
        <h2 class="text-xl font-bold text-white">Delivery Request</h2>
        <p class="text-sm text-slate-400 mt-1">A delivery agent is waiting at your locker.</p>
      </div>
      <div class="w-full flex flex-col gap-3">
        <button id="modalApproveBtn" onclick="handleApprove()" class="btn-approve w-full py-3.5 rounded-2xl text-white font-semibold text-sm flex items-center justify-center gap-2">
          <svg width="16" height="16" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/>
          </svg>
          Approve Delivery
        </button>
        <button onclick="closePopup()" class="w-full py-3 rounded-2xl text-slate-400 text-sm font-medium" style="background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.07);">Dismiss</button>
      </div>
    </div>
  </div>
</div>

<!-- TOAST -->
<div id="toast" class="toast">
  <div id="toastIcon" class="w-5 h-5 rounded-full flex-shrink-0 flex items-center justify-center" style="background:rgba(16,185,129,0.2);">
    <svg width="12" height="12" fill="none" stroke="#10b981" viewBox="0 0 24 24">
      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M5 13l4 4L19 7"/>
    </svg>
  </div>
  <div>
    <p id="toastTitle" class="font-semibold text-white text-sm">Done</p>
    <p id="toastMsg" class="text-xs text-slate-400">Action completed</p>
  </div>
</div>

<!-- PAGE -->
<div class="max-w-3xl mx-auto px-4 py-8 flex flex-col gap-6">

  <!-- HEADER -->
  <header class="flex items-center justify-between">
    <div class="flex items-center gap-3">
      <div class="w-10 h-10 rounded-xl flex items-center justify-center" style="background:linear-gradient(135deg,#6366f1,#8b5cf6);box-shadow:0 0 0 3px rgba(99,102,241,0.2);">
        <svg width="20" height="20" fill="none" stroke="white" viewBox="0 0 24 24">
          <rect x="2" y="7" width="20" height="14" rx="2" stroke-width="1.8"/>
          <path d="M16 7V5a2 2 0 00-2-2h-4a2 2 0 00-2 2v2" stroke-width="1.8"/>
          <circle cx="12" cy="13" r="1.5" fill="white"/>
        </svg>
      </div>
      <div>
        <p class="text-xs font-semibold uppercase tracking-widest text-indigo-400">SmartLock</p>
        <h1 class="text-lg font-bold text-white leading-tight">Resident Dashboard</h1>
      </div>
    </div>
    <div class="flex items-center gap-2 px-3 py-1.5 rounded-xl" style="background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.07);">
      <div class="live-dot pulse-gray" id="connDot"></div>
      <span id="connLabel" class="text-xs font-medium text-slate-500">Connecting</span>
    </div>
  </header>

  <!-- STATUS CARDS -->
  <section>
    <p class="text-xs font-semibold uppercase tracking-widest text-slate-600 mb-3">Status Panel</p>
    <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">

      <div class="glass rounded-2xl p-4 card-hover">
        <div class="flex items-center justify-between mb-3">
          <p class="text-xs font-medium text-slate-500">Request Status</p>
          <div class="w-7 h-7 rounded-lg flex items-center justify-center" style="background:rgba(99,102,241,0.12);">
            <svg width="14" height="14" fill="none" stroke="#818cf8" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9"/>
            </svg>
          </div>
        </div>
        <div id="reqBadge" class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold badge-green">
          <div class="live-dot pulse-green" style="width:6px;height:6px;"></div>
          No Request
        </div>
      </div>

      <div class="glass rounded-2xl p-4 card-hover">
        <div class="flex items-center justify-between mb-3">
          <p class="text-xs font-medium text-slate-500">Package Status</p>
          <div class="w-7 h-7 rounded-lg flex items-center justify-center" style="background:rgba(139,92,246,0.12);">
            <svg width="14" height="14" fill="none" stroke="#a78bfa" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4"/>
            </svg>
          </div>
        </div>
        <div id="pkgBadge" class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold badge-gray">
          <div class="live-dot pulse-gray" style="width:6px;height:6px;"></div>
          Unknown
        </div>
      </div>

      <div class="glass rounded-2xl p-4 card-hover">
        <div class="flex items-center justify-between mb-3">
          <p class="text-xs font-medium text-slate-500">Last Action</p>
          <div class="w-7 h-7 rounded-lg flex items-center justify-center" style="background:rgba(16,185,129,0.12);">
            <svg width="14" height="14" fill="none" stroke="#34d399" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"/>
            </svg>
          </div>
        </div>
        <p id="lastTime" class="text-sm font-semibold text-white">Never</p>
      </div>

    </div>
  </section>

  <!-- ACTION BUTTONS -->
  <section>
    <p class="text-xs font-semibold uppercase tracking-widest text-slate-600 mb-3">Actions</p>
    <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
      <button id="approveBtn" onclick="handleApprove()" class="btn-approve rounded-2xl py-4 flex items-center justify-center gap-2.5 font-semibold text-sm">
        <svg id="approveIcon" width="18" height="18" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/>
        </svg>
        <span id="approveText">Approve Delivery</span>
      </button>
      <button id="selfBtn" onclick="handleSelf()" class="btn-self rounded-2xl py-4 flex items-center justify-center gap-2.5 font-semibold text-sm">
        <svg id="selfIcon" width="18" height="18" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 11V7a4 4 0 018 0m-4 8v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2z"/>
        </svg>
        <span id="selfText">Self Unlock Locker</span>
      </button>
    </div>
  </section>

  <!-- ACTIVITY LOG -->
  <section>
    <div class="flex items-center justify-between mb-3">
      <p class="text-xs font-semibold uppercase tracking-widest text-slate-600">Activity Log</p>
      <button onclick="clearLog()" class="text-xs text-slate-600 hover:text-slate-400 transition-colors">Clear</button>
    </div>
    <div class="glass rounded-2xl p-4">
      <div id="logContainer">
        <div id="logEmpty" class="flex flex-col items-center justify-center py-8 gap-2">
          <svg width="32" height="32" fill="none" stroke="#334155" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"/>
          </svg>
          <p class="text-xs text-slate-700 font-medium">No activity yet</p>
        </div>
      </div>
    </div>
  </section>

</div>

<script>
  const socket = io();
  let logEntries = [];

  socket.on(\'connect\', () => setConn(true));
  socket.on(\'disconnect\', () => setConn(false));
  socket.on(\'update\', (data) => updateUI(data));

  function updateUI(data) {
    const reqBadge = document.getElementById(\'reqBadge\');
    if (data.request) {
      reqBadge.className = \'inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold badge-yellow\';
      reqBadge.innerHTML = \'<div class="live-dot pulse-yellow" style="width:6px;height:6px;"></div> Pending\';
      showModal();
      addLog(\'Delivery request received\', \'yellow\');
    } else {
      reqBadge.className = \'inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold badge-green\';
      reqBadge.innerHTML = \'<div class="live-dot pulse-green" style="width:6px;height:6px;"></div> No Request\';
      closePopup();
    }

    const pkgBadge = document.getElementById(\'pkgBadge\');
    const pkgRaw = (data.package || \'\').toUpperCase();
    if (pkgRaw.includes(\'PRESENT\')) {
      pkgBadge.className = \'inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold badge-green\';
      pkgBadge.innerHTML = \'<div class="live-dot pulse-green" style="width:6px;height:6px;"></div> Present\';
    } else if (pkgRaw.includes(\'EMPTY\')) {
      pkgBadge.className = \'inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold badge-red\';
      pkgBadge.innerHTML = \'<div class="live-dot pulse-red" style="width:6px;height:6px;"></div> Empty\';
    } else {
      pkgBadge.className = \'inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold badge-gray\';
      pkgBadge.innerHTML = \'<div class="live-dot pulse-gray" style="width:6px;height:6px;"></div> Unknown\';
    }

    document.getElementById(\'lastTime\').textContent = data.last || \'Never\';
  }

  function setConn(online) {
    const dot = document.getElementById(\'connDot\');
    const label = document.getElementById(\'connLabel\');
    dot.className = online ? \'live-dot pulse-green\' : \'live-dot pulse-red\';
    label.textContent = online ? \'Live\' : \'Offline\';
    label.style.color = online ? \'#34d399\' : \'#f87171\';
  }

  function showModal() { document.getElementById(\'popup\').classList.add(\'visible\'); }
  function closePopup() { document.getElementById(\'popup\').classList.remove(\'visible\'); }

  async function handleApprove() {
    const btn = document.getElementById(\'approveBtn\');
    const text = document.getElementById(\'approveText\');
    const modalBtn = document.getElementById(\'modalApproveBtn\');
    btn.disabled = true;
    if (modalBtn) modalBtn.disabled = true;
    text.textContent = \'Approving...\';
    try {
      await fetch(\'/approve\', { method: \'POST\' });
      addLog(\'Delivery approved - locker unlocked\', \'green\');
      showToast(\'Approved\', \'Delivery approved and locker unlocked\', \'green\');
      closePopup();
    } catch (e) {
      showToast(\'Error\', \'Could not reach server\', \'red\');
    } finally {
      btn.disabled = false;
      if (modalBtn) modalBtn.disabled = false;
      text.textContent = \'Approve Delivery\';
    }
  }

  async function handleSelf() {
    const btn = document.getElementById(\'selfBtn\');
    const text = document.getElementById(\'selfText\');
    btn.disabled = true;
    text.textContent = \'Unlocking...\';
    try {
      await fetch(\'/self\', { method: \'POST\' });
      addLog(\'Self unlock triggered\', \'amber\');
      showToast(\'Unlocked\', \'Locker unlocked successfully\', \'amber\');
    } catch (e) {
      showToast(\'Error\', \'Could not reach server\', \'red\');
    } finally {
      btn.disabled = false;
      text.textContent = \'Self Unlock Locker\';
    }
  }

  function showToast(title, msg, type) {
    const toast = document.getElementById(\'toast\');
    document.getElementById(\'toastTitle\').textContent = title;
    document.getElementById(\'toastMsg\').textContent = msg;
    const colors = {
      green: { bg: \'rgba(16,185,129,0.2)\', stroke: \'#10b981\', path: \'M5 13l4 4L19 7\' },
      amber: { bg: \'rgba(245,158,11,0.2)\', stroke: \'#f59e0b\', path: \'M12 9v2m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z\' },
      red:   { bg: \'rgba(239,68,68,0.2)\',  stroke: \'#ef4444\', path: \'M6 18L18 6M6 6l12 12\' },
      yellow:{ bg: \'rgba(251,191,36,0.2)\', stroke: \'#fbbf24\', path: \'M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0\' },
    };
    const c = colors[type] || colors.green;
    const iconEl = document.getElementById(\'toastIcon\');
    iconEl.style.background = c.bg;
    iconEl.innerHTML = `<svg width="12" height="12" fill="none" stroke="${c.stroke}" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="${c.path}"/></svg>`;
    toast.classList.add(\'show\');
    setTimeout(() => toast.classList.remove(\'show\'), 4000);
  }

  function addLog(description, color) {
    const container = document.getElementById(\'logContainer\');
    const empty = document.getElementById(\'logEmpty\');
    if (empty) empty.remove();
    const now = new Date();
    const timeStr = now.toLocaleTimeString(\'en-IN\', { hour: \'2-digit\', minute: \'2-digit\', second: \'2-digit\' });
    const dateStr = now.toLocaleDateString(\'en-IN\', { day: \'numeric\', month: \'short\' });
    const colorMap = { green: \'#10b981\', amber: \'#f59e0b\', red: \'#ef4444\', indigo: \'#818cf8\', yellow: \'#fbbf24\' };
    const clr = colorMap[color] || \'#818cf8\';
    const entry = document.createElement(\'div\');
    entry.className = \'log-entry\';
    entry.innerHTML = `
      <div class="log-line" style="background:${clr}40;"></div>
      <div class="flex flex-col gap-0.5 py-0.5">
        <p class="text-xs font-semibold" style="color:${clr};">${description}</p>
        <p class="text-xs text-slate-600">${timeStr} &nbsp;&middot;&nbsp; ${dateStr}</p>
      </div>
    `;
    container.insertBefore(entry, container.firstChild);
  }

  function clearLog() {
    document.getElementById(\'logContainer\').innerHTML = `
      <div id="logEmpty" class="flex flex-col items-center justify-center py-8 gap-2">
        <svg width="32" height="32" fill="none" stroke="#334155" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"/>
        </svg>
        <p class="text-xs text-slate-700 font-medium">No activity yet</p>
      </div>
    `;
  }

  window.addEventListener(\'load\', () => addLog(\'Dashboard connected\', \'indigo\'));

  // backward-compat aliases
  async function approve() { await handleApprove(); }
  async function selfOpen() { await handleSelf(); }
</script>

</body>
</html>
'''

# ---- DELIVERY REQUEST ----
@app.route('/new-request', methods=['POST'])
def new_request():
    print("REQUEST RECEIVED")
    state["request"] = True
    send_update()
    return "OK"

# ---- APPROVE ----
@app.route('/approve', methods=['POST'])
def approve():
    global unlock_mode, _lock_timer
    print("APPROVE CLICKED")

    cancel_lock_timer()          # cancel any running timer from a previous action
    send_command('P')            # unlock solenoid for delivery
    unlock_mode = "delivery"     # serial_loop will watch for STATUS:PRESENT

    state["request"] = False
    state["last"] = time.strftime("%H:%M:%S")
    send_update()
    return "OK"

# ---- SELF UNLOCK ----
@app.route('/self', methods=['POST'])
def self_open():
    global unlock_mode, _lock_timer
    print("SELF OPEN CLICKED")

    cancel_lock_timer()          # cancel any running timer
    send_command('C')            # unlock solenoid for customer
    unlock_mode = "self"

    # Always lock after 8 seconds, regardless of package state
    print("Self unlock: locking in 8 seconds...")
    _lock_timer = threading.Timer(
        8.0, lock_solenoid, args=["self unlock, 8s elapsed"]
    )
    _lock_timer.daemon = True
    _lock_timer.start()

    state["last"] = time.strftime("%H:%M:%S")
    send_update()
    return "OK"

# ---- RUN ----
socketio.run(app, host='0.0.0.0', port=5001)