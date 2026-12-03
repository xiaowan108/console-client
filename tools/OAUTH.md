# pCloud OAuth login and diagnostics

This standalone Python utility obtains an OAuth access token using your own pCloud application and tests read-only HTTP API access. It does not configure or log in the native pCloudCC client.

## Requirements

- Python 3
- requests (Ubuntu/Debian: `sudo apt install python3-requests`)
- A registered pCloud application: https://docs.pcloud.com/my_apps/

## Usage

From the repository root:

```bash
python3 tools/pcloud_oauth_login.py
```

1. Enter your application's Client ID and Client Secret. The secret is hidden.
2. Open the displayed authorization URL in your browser and approve access.
3. Copy the authorization code into the terminal (hidden input).
4. Review the API test results. The utility selects the US or EU API host using the returned location ID.
5. Optionally display the access token by answering y. Do not share the token or terminal output containing it.

The script uses authorization code flow, not implicit grant. It requests reapproval and uses HTTPS with normal certificate verification. Credentials are not embedded or saved to disk by the script. Displaying the token may expose it in terminal scrollback.

## Results

| Result | Meaning |
| --- | --- |
| 0 | Success |
| 2094 | Invalid access token |
| 2096 | Method requires an application with full access |

The utility tests userinfo, listfolder (root), and diff (last=0). A successful userinfo and listfolder with diff returning 2096 means the application can access those read APIs but lacks the access required for diff. Reauthorizing alone did not resolve this in testing. Contact pCloud about application access; no undocumented scope is assumed.

The native client depends on diff for synchronization. Successful authorization alone does not establish native client compatibility.

## Binary API diagnostic

```bash
python3 tools/probe_binary_oauth.py --region us
# For EU accounts use --region eu
```

Enter the token privately. This separate diagnostic compares legacy auth and OAuth access_token parameters.
