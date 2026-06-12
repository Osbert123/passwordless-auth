// ─────────────────────────────────────────
// UTILITIES
// ─────────────────────────────────────────

function showMessage(text, type) {
    const msg = document.getElementById('message');
    msg.textContent = text;
    msg.className = `message ${type}`;
    msg.style.display = 'block';
}

function setLoading(btnId, loading, defaultText) {
    const btn = document.getElementById(btnId);
    btn.disabled = loading;
    btn.textContent = loading ? 'Please wait...' : defaultText;
}

// Convert base64url to ArrayBuffer (browser needs this format)
function base64urlToBuffer(base64url) {
    const base64 = base64url.replace(/-/g, '+').replace(/_/g, '/');
    const padded = base64.padEnd(base64.length + (4 - base64.length % 4) % 4, '=');
    const binary = atob(padded);
    const buffer = new ArrayBuffer(binary.length);
    const view = new Uint8Array(buffer);
    for (let i = 0; i < binary.length; i++) {
        view[i] = binary.charCodeAt(i);
    }
    return buffer;
}

// Convert ArrayBuffer back to base64url (to send to server)
function bufferToBase64url(buffer) {
    const bytes = new Uint8Array(buffer);
    let binary = '';
    for (let i = 0; i < bytes.byteLength; i++) {
        binary += String.fromCharCode(bytes[i]);
    }
    return btoa(binary).replace(/\+/g, '-').replace(/\//g, '_').replace(/=/g, '');
}


// ─────────────────────────────────────────
// REGISTRATION FLOW
// ─────────────────────────────────────────

async function startRegistration() {
    const username = document.getElementById('username').value.trim();

    if (!username) {
        showMessage('Please enter a username.', 'error');
        return;
    }

    setLoading('registerBtn', true, 'Register with Biometric');

    try {
        // Step 1: Get registration challenge from server
        const optionsRes = await fetch('/register/begin', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username })
        });

        const options = await optionsRes.json();

        if (!optionsRes.ok) {
            showMessage(options.error || 'Registration failed.', 'error');
            setLoading('registerBtn', false, 'Register with Biometric');
            return;
        }

        // Step 2: Convert challenge and user id to ArrayBuffer
        options.challenge = base64urlToBuffer(options.challenge);
        options.user.id = base64urlToBuffer(options.user.id);

        if (options.excludeCredentials) {
            options.excludeCredentials = options.excludeCredentials.map(cred => ({
                ...cred,
                id: base64urlToBuffer(cred.id)
            }));
        }

        // Step 3: Trigger biometric prompt in browser
        const credential = await navigator.credentials.create({ publicKey: options });

        // Step 4: Prepare response to send to server
        const credentialData = {
            id: credential.id,
            rawId: bufferToBase64url(credential.rawId),
            type: credential.type,
            response: {
                clientDataJSON: bufferToBase64url(credential.response.clientDataJSON),
                attestationObject: bufferToBase64url(credential.response.attestationObject),
            }
        };

        // Step 5: Send to server for verification
        const verifyRes = await fetch('/register/complete', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(credentialData)
        });

        const result = await verifyRes.json();

        if (verifyRes.ok) {
            showMessage('Registration successful! You can now sign in.', 'success');
            setTimeout(() => window.location.href = '/login', 2000);
        } else {
            showMessage(result.error || 'Registration failed.', 'error');
        }

    } catch (err) {
        if (err.name === 'NotAllowedError') {
            showMessage('Biometric prompt was cancelled or timed out.', 'error');
        } else {
            showMessage(`Error: ${err.message}`, 'error');
        }
    }

    setLoading('registerBtn', false, 'Register with Biometric');
}


// ─────────────────────────────────────────
// LOGIN FLOW
// ─────────────────────────────────────────

async function startLogin() {
    const username = document.getElementById('username').value.trim();

    if (!username) {
        showMessage('Please enter your username.', 'error');
        return;
    }

    setLoading('loginBtn', true, 'Sign In with Biometric');

    try {
        // Step 1: Get authentication challenge from server
        const optionsRes = await fetch('/login/begin', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username })
        });

        const options = await optionsRes.json();

        if (!optionsRes.ok) {
            showMessage(options.error || 'Login failed.', 'error');
            setLoading('loginBtn', false, 'Sign In with Biometric');
            return;
        }

        // Step 2: Convert challenge to ArrayBuffer
        options.challenge = base64urlToBuffer(options.challenge);

        if (options.allowCredentials) {
            options.allowCredentials = options.allowCredentials.map(cred => ({
                ...cred,
                id: base64urlToBuffer(cred.id)
            }));
        }

        // Step 3: Trigger biometric prompt
        const assertion = await navigator.credentials.get({ publicKey: options });

        // Step 4: Prepare response to send to server
        const assertionData = {
            id: assertion.id,
            rawId: bufferToBase64url(assertion.rawId),
            type: assertion.type,
            response: {
                clientDataJSON: bufferToBase64url(assertion.response.clientDataJSON),
                authenticatorData: bufferToBase64url(assertion.response.authenticatorData),
                signature: bufferToBase64url(assertion.response.signature),
                userHandle: assertion.response.userHandle
                    ? bufferToBase64url(assertion.response.userHandle)
                    : null,
            }
        };

        // Step 5: Send to server for verification
        const verifyRes = await fetch('/login/complete', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(assertionData)
        });

        const result = await verifyRes.json();

        if (verifyRes.ok) {
            showMessage('Login successful! Redirecting...', 'success');
            setTimeout(() => window.location.href = '/dashboard', 1500);
        } else {
            showMessage(result.error || 'Login failed.', 'error');
        }

    } catch (err) {
        if (err.name === 'NotAllowedError') {
            showMessage('Biometric prompt was cancelled or timed out.', 'error');
        } else {
            showMessage(`Error: ${err.message}`, 'error');
        }
    }

    setLoading('loginBtn', false, 'Sign In with Biometric');
}
