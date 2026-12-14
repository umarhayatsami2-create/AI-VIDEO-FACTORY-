# Google Drive connection setup

The repository contains an optional uploader for the finished MP4, artwork, narration WAV, and SRT captions. It uses Google's official Drive API.

## One-time setup

1. Create a Google Cloud project and enable the Google Drive API.
2. Configure the OAuth consent screen. For a personal Gmail account, use **External** and add your own address as a test user.
3. Create a **Desktop app** OAuth client and download its JSON file. Keep it private.
4. Create a destination folder in Google Drive and copy its folder ID.
5. Generate a refresh token locally using the helper at `scripts/google_drive_oauth.py`:
   - Install Python 3.11 or newer if needed.
   - Download the repository to your computer (GitHub → Code → Download ZIP), then extract it.
   - Open Command Prompt in the extracted repository folder.
   - Run `python -m pip install "google-auth-oauthlib>=1.2"`.
   - Run `python scripts/google_drive_oauth.py "C:\\path\\to\\your\\downloaded-client-secret.json"`, replacing the path with the actual downloaded JSON file path.
   - A browser window opens. Sign in to the Google account that owns the destination Drive folder and approve the requested Drive file access.
   - The helper creates a private `token.json` file in the repository folder. Open it locally and copy the value of `refresh_token`; never share or commit this file.
6. In GitHub, open repository Settings → Secrets and variables → Actions → New repository secret. Add:
   - `GOOGLE_CLIENT_ID` (from the Desktop client JSON)
   - `GOOGLE_CLIENT_SECRET` (from the Desktop client JSON)
   - `GOOGLE_REFRESH_TOKEN` (from the local `token.json`)
   - `GOOGLE_DRIVE_FOLDER_ID` (from the Drive folder URL)

Once all four secrets exist, approved-video production runs can upload the MP4 and companion files. If credentials are absent, upload safely skips and the GitHub artifact remains available.

## Security and cost

- Never paste OAuth credentials or tokens into chat, issues, or source files.
- The uploader requests only the `drive.file` scope.
- Google Drive storage remains subject to the account's free 15 GB quota.
- Do not enable billing or paid services. Stop if Google Cloud requires billing.
- A live upload has not yet been tested.
- While an OAuth app is in **Testing**, Google may expire refresh tokens after seven days. If that happens, the account owner must authorize again. Do not publish the app publicly just to avoid this.
