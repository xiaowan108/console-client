#!/usr/bin/env python3
"""Authorize a pCloud application and test read-only API permissions."""
import getpass
from urllib.parse import urlencode
import requests

def main():
    client_id = input("Client ID: ").strip()
    client_secret = getpass.getpass("Client Secret: ").strip()
    if not client_id or not client_secret:
        raise SystemExit("Client ID and Client Secret are required.")
    url = "https://my.pcloud.com/oauth2/authorize?" + urlencode({
        "client_id": client_id,
        "response_type": "code",
        "force_reapprove": 1,
    })
    print("\nOpen this URL in your browser:\n" + url)
    code = getpass.getpass("\nAuthorization Code: ").strip()
    r = requests.post("https://api.pcloud.com/oauth2_token", data={
        "client_id": client_id, "client_secret": client_secret, "code": code,
    }, timeout=30)
    r.raise_for_status()
    data = r.json()
    if data.get("result") != 0:
        raise SystemExit("Authorization failed: " + str(data.get("result")))
    token = data["access_token"]
    location = data.get("locationid")
    print("\nAuthorization successful")
    print("Location ID:", location)
    print("User ID:", data.get("userid"))
    if location not in (1, 2):
        raise SystemExit("Unknown account region")
    host = "eapi.pcloud.com" if location == 2 else "api.pcloud.com"
    for method, params in [
        ("userinfo", {}),
        ("listfolder", {"folderid": 0}),
        ("diff", {"last": 0}),
    ]:
        r = requests.post(f"https://{host}/{method}",
                          headers={"Authorization": "Bearer " + token},
                          data=params, timeout=30)
        r.raise_for_status()
        result = r.json()
        print(method, "Result:", result.get("result"),
              "Error:", result.get("error", ""))
    if input("\nDisplay Access Token? [y/N]: ").strip().lower() == "y":
        print(token)

if __name__ == "__main__":
    try:
        main()
    except (requests.RequestException, ValueError, KeyError) as exc:
        raise SystemExit("Request failed: " + type(exc).__name__) from None
