# 📦 SmartLock: IoT-Based Smart Delivery System

## 📝 Abstract
SmartLock is a double-sided IoT solution designed to solve the "last-mile" delivery problem for residential buildings. It consists of a hardware-integrated smart locker and two specialized web portals (Resident and Delivery). The system provides a secure, contactless way for delivery agents to drop off packages by requesting access from the resident in real-time. Key features include glassmorphism UI/UX design, real-time status updates via WebSockets, and a "Smart Locking" algorithm that ensures the locker is only closed after package detection.

---

## 🚀 1. Introduction
Modern e-commerce requires a way to receive packages securely even when the resident is not at the door. SmartLock bridges the gap between hardware (Arduino) and the web (Flask) to provide a seamless interaction. 

*   **Resident Dashboard:** Allows the user to monitor locker status, approve incoming requests, and trigger self-unlock.
*   **Delivery Portal:** A mobile-optimized interface accessed via QR code on the locker, allowing agents to request entry without needing the resident's physical presence.

---

## 🏗️ 2. Methodology
The system follows a distributed architecture where the backend acts as a relay between the software interfaces and the physical hardware.

### 🔌 Communication Flow
1.  **Request Initiation:** The Delivery Agent clicks "Request" on the portal.
2.  **Server Relay:** The Delivery Server (Port 5000) sends an HTTP POST request to the Resident Server (Port 5001).
3.  **Real-time Notification:** The Resident Server emits a `Socket.IO` event to the browser, triggering an immediate modal alert.
4.  **Hardware Toggle:** Upon approval, the server sends a Serial command to the Arduino.
5.  **Feedback Loop:** Arduino reports back package status, which is instantly updated on the UI via WebSockets.

---

## 💻 3. Implementation Details

### 🛠️ Software Stack
*   **Backend:** Python 3.x, Flask (Web Framework).
*   **Real-time:** Flask-SocketIO (WebSocket implementation for low-latency updates).
*   **Hardware Interface:** PySerial (Serial communication with Arduino).
*   **Frontend:** HTML5, CSS3 (Vanilla + Tailwind CSS), JavaScript (Vanilla ES6).
*   **Tunneling:** Ngrok (Exposure of local server to public internet).

### ⚙️ Smart Locking Logic
The implementation includes a state-aware locking mechanism to ensure security:
*   **Delivery Mode:** 
    *   Solenoid unlocks and stays open.
    *   System monitors for `STATUS:PRESENT`.
    *   Once package is detected, a 5-second safety timer starts before sending the `L` (Lock) command.
*   **Self-Unlock Mode:**
    *   Solenoid unlocks for the resident.
    *   A fixed 8-second timer triggers an automatic re-lock command.

---

## 🔌 4. Hardware Details

### 📟 Main Components
1.  **Microcontroller:** Arduino Uno/Nano.
2.  **Actuator:** 12V Solenoid Bolt Lock.
3.  **Control:** 1-Channel Relay Module (to switch the 12V power to the solenoid).
4.  **Sensor:** IR Proximity Sensor or Limit Switch (to detect package presence).
5.  **Power:** 12V DC Adapter (for Solenoid) + 5V USB (for Arduino).

### 📬 Serial Protocol
The backend and Arduino communicate using a simplified character protocol:
*   **`P`**: Approve/Unlock (Delivery Mode).
*   **`C`**: Customer Self-Unlock.
*   **`L`**: Lock Command.
*   **`STATUS:PRESENT`**: Sent by Arduino when sensor is triggered.
*   **`STATUS:EMPTY`**: Sent by Arduino when sensor is cleared.

---

## 🛠️ 5. Deployment Guide
1.  **Environment Setup:** Create virtual environment and install requirements (`flask`, `flask-socketio`, `pyserial`, `requests`).
2.  **Hardware Connection:** Connect Arduino to `COM3` (baud rate 9600).
3.  **Local Launch:** Run `python customer/app.py` and `python delivery/app.py`.
4.  **Public Access:** Run `ngrok http 5000` to generate the QR-scannable link.

---

> [!TIP]
> **Production Recommendation**
> For high-volume use, consider migrating from the local `threading` mode to an eventlet/gevent server for better WebSocket performance.

> [!WARNING]
> **Safety Notice**
> Ensure the 12V power supply for the solenoid is shared via a common ground with the Arduino to prevent serial communication glitches.
