"""Save your Total Connect Comfort login to the macOS Keychain.

Run once: python store_credentials.py
tcc.py reads the login from the Keychain, so it never sits in a file.
"""
import getpass

import keyring

SERVICE = "tcc-honeywell"

email = input("TCC email: ").strip()
password = getpass.getpass("TCC password: ")
keyring.set_password(SERVICE, "email", email)
keyring.set_password(SERVICE, "password", password)
print("Saved to Keychain.")
