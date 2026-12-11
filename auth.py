"""
auth.py - Authentication for the Music Playlist Sorter.

- Passwords are hidden while typing (getpass).
- Passwords are stored as SHA-256 hashes, not as plain text.
"""

import getpass
import hashlib
import time

MAX_ATTEMPTS = 3            # wrong tries allowed before a lockout
LOCKOUT_SECONDS = 5 * 60    # lockout length: 5 minutes


def hash_password(password):
    
    #Turn a password into a SHA-256 hash.
    
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


# The pre-created users: username -> password hash
USERS = {
    "alice": hash_password("alice123"),
    "User123": hash_password("Givemetheykey123"),
}

_failed_attempts = {}   # username -> number of wrong tries so far
_locked_until = {}      # username -> time (in seconds) when the lockout ends


def reset_state():
    """Clear all failed-attempt counters and lockouts (used by the tests)."""
    _failed_attempts.clear()
    _locked_until.clear()


def is_locked(username):
    """Check whether a user is currently locked out."""

    until = _locked_until.get(username)
    if until is None:
        return False
    if time.time() >= until:
        del _locked_until[username]   # the lockout is over
        return False
    return True


def seconds_left(username):
    """Return how many whole seconds are left in a user's lockout."""
    if not is_locked(username):
        return 0
    return max(0, int(_locked_until[username] - time.time()))


def lockout_message(username):

    minutes, seconds = divmod(seconds_left(username), 60)
    return f"Too many failed attempts. Try again in {minutes}m {seconds}s."


def attempt_login(username, password):
    """Try to log in once and update the attempt counter."""
    # A locked-out user cannot try at all
    if is_locked(username):
        return "locked", lockout_message(username)

    # Correct details: reset the counter and let them in
    if USERS.get(username) == hash_password(password):
        _failed_attempts[username] = 0
        return "ok", f"Login successful. Welcome, {username}!"

    # Wrong details: count the failure
    failures = _failed_attempts.get(username, 0) + 1
    if failures >= MAX_ATTEMPTS:
        _failed_attempts[username] = 0
        _locked_until[username] = time.time() + LOCKOUT_SECONDS
        return "locked", "Too many failed attempts. This user is locked for 5 minutes."

    _failed_attempts[username] = failures
    left = MAX_ATTEMPTS - failures
    return "fail", f"Incorrect username or password. {left} attempt(s) left."


def login():
    """
    Ask for a username and a hidden password until login succeeds,
    the user is locked out, or they cancel with an empty username.

    Returns:
        str or None: the username if login worked, otherwise None.
    """
    print("\n--- Login (press Enter on an empty username to go back) ---")
    while True:
        username = input("Username: ").strip()
        if username == "":
            return None

        # Check the lockout before asking for a password
        if is_locked(username):
            print(lockout_message(username))
            return None

        password = getpass.getpass("Password: ")   # typing is hidden
        if password == "":
            print("Password cannot be empty.")
            continue

        status, message = attempt_login(username, password)
        print(message)
        if status == "ok":
            return username
        if status == "locked":
            return None