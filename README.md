# 🔐 Passwordless Authentication with FIDO2/WebAuthn

A full-stack web application demonstrating passwordless authentication using the **FIDO2/WebAuthn** standard. Users can register and log in using biometrics (fingerprint, Face ID) or hardware security keys — no passwords required.

---

## 📸 Screenshots

> Register, authenticate, and access the dashboard — all without a password.

---

## 🧠 How It Works

WebAuthn is a W3C standard that allows servers to register and authenticate users using public-key cryptography instead of passwords.

### Registration Flow
1. User enters a username
2. Server generates a cryptographic challenge
3. Browser prompts user for biometric/security key
4. Device creates a **public/private key pair**
5. Public key is stored on the server; private key never leaves the device

### Authentication Flow
1. User enters their username
2. Server sends a challenge + list of allowed credential IDs
3. Browser prompts user for biometric/security key
4. Device signs the challenge with the **private key**
5. Server verifies the signature using the stored **public key** ✅

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3, Flask |
| WebAuthn Library | py_webauthn (duo-labs) v2.7.1 |
| Database | SQLite |
| Frontend | HTML, CSS, JavaScript (WebAuthn Browser API) |
| HTTPS | mkcert (local trusted certificate) |
| Testing | Chromium DevTools Virtual Authenticator |

---

## 📁 Project Structure
---

## ⚙️ Setup & Installation

### Prerequisites
- Python 3.10+
- pip
- mkcert
- Chromium browser

### 1. Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/passwordless-auth.git
cd passwordless-auth
```

### 2. Create virtual environment
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

> ⚠️ Note: The modern py_webauthn library must be installed from GitHub:
> ```bash
> pip install git+https://github.com/duo-labs/py_webauthn.git
> ```

### 4. Set up HTTPS certificate
```bash
sudo apt install mkcert libnss3-tools -y
mkcert -install
mkcert localhost
certutil -d sql:$HOME/.pki/nssdb -A -t "CT,," -n "mkcert" -i "$(mkcert -CAROOT)/rootCA.pem"
```

### 5. Run the application
```bash
python3 app.py
```

### 6. Open in browser
---

## 🔒 Security Features

- **No passwords stored** — only public keys in the database
- **Challenge-response authentication** — prevents replay attacks
- **Credential binding** — each login challenge is restricted to the specific user's registered credentials, preventing cross-account authentication
- **Sign count validation** — detects cloned authenticators
- **HTTPS enforced** — WebAuthn requires a secure context
- **Origin validation** — server rejects requests from unexpected origins

---

## 🧪 Testing with Virtual Authenticator

Since this runs in a VM environment, testing uses Chromium's built-in virtual authenticator:

1. Open Chromium and navigate to `https://localhost:5000`
2. Press **F12** to open DevTools
3. Go to **⋮ → More tools → WebAuthn**
4. Check **Enable virtual authenticator environment**
5. Click **Add authenticator** with these settings:
   - Protocol: `ctap2`
   - Transport: `internal`
   - Supports resident keys: ✅
   - Supports user verification: ✅
6. Register and log in normally

---

## 📚 References

- [W3C WebAuthn Specification](https://www.w3.org/TR/webauthn/)
- [FIDO Alliance](https://fidoalliance.org/)
- [duo-labs/py_webauthn](https://github.com/duo-labs/py_webauthn)
- [MDN WebAuthn API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Authentication_API)

---

## 👤 Author

**Osbert** — CY384 Cybersecurity Lab Work II  
Topic 16: Passwordless Authentication

---

## 📄 License

This project is for academic purposes.
