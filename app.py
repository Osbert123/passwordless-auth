import os
import json
import base64
from flask import Flask, request, jsonify, session, render_template, redirect
import webauthn
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    UserVerificationRequirement,
    ResidentKeyRequirement,
)
from webauthn.helpers import bytes_to_base64url, base64url_to_bytes
from database import init_db, create_user, get_user_by_username, get_user_by_id, save_credential, get_credential, get_credentials_by_user, update_sign_count

app = Flask(__name__)
app.secret_key = os.urandom(24)

# Configuration
RP_ID = "localhost"
RP_NAME = "Passwordless Auth Demo"
ORIGIN = "https://localhost:5000"

# Initialize database on startup
init_db()

# ─────────────────────────────────────────
# REGISTRATION — Step 1: Generate Challenge
# ─────────────────────────────────────────
@app.route('/register/begin', methods=['POST'])
def register_begin():
    data = request.get_json()
    username = data.get('username', '').strip()

    if not username:
        return jsonify({'error': 'Username is required'}), 400

    # Check if user already exists
    existing_user = get_user_by_username(username)
    if existing_user:
        return jsonify({'error': 'Username already taken'}), 400

    # Generate registration options
    user_id = os.urandom(32)
    registration_options = webauthn.generate_registration_options(
        rp_id=RP_ID,
        rp_name=RP_NAME,
        user_id=user_id,
        user_name=username,
        authenticator_selection=AuthenticatorSelectionCriteria(
            user_verification=UserVerificationRequirement.PREFERRED,
            resident_key=ResidentKeyRequirement.PREFERRED,
        ),
    )

    # Store challenge and user info in session
    session['registration_challenge'] = bytes_to_base64url(registration_options.challenge)
    session['pending_username'] = username
    session['pending_user_id'] = bytes_to_base64url(user_id)

    return jsonify(json.loads(webauthn.options_to_json(registration_options)))


# ──────────────────────────────────────────
# REGISTRATION — Step 2: Verify & Save Cred
# ──────────────────────────────────────────
@app.route('/register/complete', methods=['POST'])
def register_complete():
    data = request.get_json()

    challenge = base64url_to_bytes(session.get('registration_challenge'))
    username = session.get('pending_username')

    if not challenge or not username:
        return jsonify({'error': 'Session expired, please try again'}), 400

    try:
        verification = webauthn.verify_registration_response(
            credential=data,
            expected_challenge=challenge,
            expected_rp_id=RP_ID,
            expected_origin=ORIGIN,
        )
    except Exception as e:
        return jsonify({'error': f'Registration failed: {str(e)}'}), 400

    # Save user and credential to database
    user_id = create_user(username)
    if not user_id:
        return jsonify({'error': 'Username already taken'}), 400

    save_credential(
        user_id=user_id,
        credential_id=verification.credential_id,
        public_key=verification.credential_public_key,
        sign_count=verification.sign_count,
    )

    session.clear()
    return jsonify({'status': 'ok', 'message': f'User {username} registered successfully!'})


# ─────────────────────────────────────────
# LOGIN — Step 1: Generate Challenge
# ─────────────────────────────────────────
@app.route('/login/begin', methods=['POST'])
def login_begin():
    data = request.get_json()
    username = data.get('username', '').strip()

    if not username:
        return jsonify({'error': 'Username is required'}), 400

    user = get_user_by_username(username)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    credentials = get_credentials_by_user(user['id'])
    if not credentials:
        return jsonify({'error': 'No credentials registered for this user'}), 404

    # Build allowed credentials list — restricts login to THIS user's credentials only
    from webauthn.helpers.structs import PublicKeyCredentialDescriptor
    allowed_credentials = [
        PublicKeyCredentialDescriptor(id=cred['credential_id'])
        for cred in credentials
    ]

    authentication_options = webauthn.generate_authentication_options(
        rp_id=RP_ID,
        user_verification=UserVerificationRequirement.PREFERRED,
        allow_credentials=allowed_credentials,
    )

    session['authentication_challenge'] = bytes_to_base64url(authentication_options.challenge)
    session['authenticating_username'] = username

    return jsonify(json.loads(webauthn.options_to_json(authentication_options)))


# ─────────────────────────────────────────
# LOGIN — Step 2: Verify Signature
# ─────────────────────────────────────────
@app.route('/login/complete', methods=['POST'])
def login_complete():
    data = request.get_json()

    challenge = base64url_to_bytes(session.get('authentication_challenge'))
    username = session.get('authenticating_username')

    if not challenge or not username:
        return jsonify({'error': 'Session expired, please try again'}), 400

    user = get_user_by_username(username)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    # Find the matching credential
    credential_id = base64url_to_bytes(data['id'])
    stored_cred = get_credential(credential_id)

    if not stored_cred:
        return jsonify({'error': 'Credential not found'}), 404

    try:
        verification = webauthn.verify_authentication_response(
            credential=data,
            expected_challenge=challenge,
            expected_rp_id=RP_ID,
            expected_origin=ORIGIN,
            credential_public_key=stored_cred['public_key'],
            credential_current_sign_count=stored_cred['sign_count'],
        )
    except Exception as e:
        return jsonify({'error': f'Authentication failed: {str(e)}'}), 400

    # Update sign count to prevent replay attacks
    update_sign_count(credential_id, verification.new_sign_count)

    session.clear()
    session['logged_in_user'] = username
    return jsonify({'status': 'ok', 'message': f'Welcome back, {username}!'})


# ─────────────────────────────────────────
# PAGES
# ─────────────────────────────────────────
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register')
def register_page():
    return render_template('register.html')

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    user = session.get('logged_in_user')
    if not user:
        return render_template('login.html')
    return render_template('dashboard.html', username=user)

@app.route('/logout')
def logout():
    session.clear()
    return redirect("/")


if __name__ == '__main__':
    app.run(debug=True, host="localhost", port=5000, ssl_context=("localhost.pem", "localhost-key.pem"))
